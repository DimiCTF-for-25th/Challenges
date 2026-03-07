#!/usr/bin/env python3
import os
import select
import signal
import socket
import subprocess
import sys
import time


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "31337"))
MEM_MB = os.getenv("MEM_MB", "100M")
BOOT_MODE = os.getenv("BOOT_MODE", "auto")
BUFFER_KB = int(os.getenv("BUFFER_KB", "128"))
RESTART_DELAY = float(os.getenv("RESTART_DELAY", "0.05"))
QEMU_BIN = os.getenv("QEMU_BIN", "qemu-system-x86_64")
QEMU_MACHINE = os.getenv("QEMU_MACHINE", "")
PROMPT_MARKER = b"What you can do"


def resolve_path(env_name: str, *fallbacks: str) -> str:
    value = os.getenv(env_name)
    candidates = [value] if value else list(fallbacks)
    for candidate in candidates:
        path = candidate if os.path.isabs(candidate) else os.path.join(BASE_DIR, candidate)
        if os.path.exists(path):
            return path
    candidate = candidates[0]
    return candidate if os.path.isabs(candidate) else os.path.join(BASE_DIR, candidate)


ISO_PATH = resolve_path("ISO_PATH", "OS.iso")
KERNEL32_PATH = resolve_path("KERNEL32_PATH", "kernel_x86.bin", "iso/kernel_x86.bin")
KERNEL64_PATH = resolve_path("KERNEL64_PATH", "kernel_x64.bin", "iso/kernel_x64.bin")


def have_kvm() -> bool:
    try:
        fd = os.open("/dev/kvm", os.O_RDWR)
    except OSError:
        return False
    os.close(fd)
    return True


def kernel_paths_exist() -> bool:
    return os.path.isfile(KERNEL32_PATH) and os.path.isfile(KERNEL64_PATH)


def resolve_boot_mode() -> str:
    mode = BOOT_MODE.lower()
    if mode not in {"auto", "direct", "iso"}:
        raise ValueError(f"Unsupported BOOT_MODE: {BOOT_MODE}")

    if mode == "auto":
        if kernel_paths_exist():
            return "direct"
        if os.path.isfile(ISO_PATH):
            return "iso"
        raise FileNotFoundError(
            f"Neither direct boot kernels nor ISO found: {KERNEL32_PATH}, {KERNEL64_PATH}, {ISO_PATH}"
        )

    if mode == "direct":
        if not kernel_paths_exist():
            raise FileNotFoundError(
                f"Direct boot requires both kernels: {KERNEL32_PATH}, {KERNEL64_PATH}"
            )
        return mode

    if not os.path.isfile(ISO_PATH):
        raise FileNotFoundError(f"ISO not found: {ISO_PATH}")
    return mode


def resolve_machine(mode: str) -> str:
    if QEMU_MACHINE:
        return QEMU_MACHINE
    if mode == "direct":
        return "isapc"
    return "pc"


def build_machine_arg(machine: str, accel: str) -> str:
    if machine == "pc":
        return f"pc,accel={accel},acpi=off,vmport=off"
    return f"{machine},accel={accel}"


def build_qemu_cmd() -> tuple[list[str], str, str]:
    boot_mode = resolve_boot_mode()
    accel = "kvm" if have_kvm() else "tcg"
    cpu = "host" if accel == "kvm" else "qemu64"
    machine = resolve_machine(boot_mode)

    cmd = [
        QEMU_BIN,
        "-machine",
        build_machine_arg(machine, accel),
        "-cpu",
        cpu,
        "-m",
        MEM_MB,
        "-nodefaults",
        "-no-user-config",
        "-display",
        "none",
        "-monitor",
        "none",
        "-parallel",
        "none",
        "-serial",
        "stdio",
    ]

    if boot_mode == "direct":
        cmd += [
            "-kernel",
            KERNEL32_PATH,
            "-initrd",
            KERNEL64_PATH,
        ]
    else:
        cmd += [
            "-drive",
            f"file={ISO_PATH},if=virtio,cache=unsafe,aio=threads,readonly=on",
            "-boot",
            "menu=off",
        ]

    return cmd, boot_mode, accel


def set_socket_options(sock: socket.socket) -> None:
    for level, optname, value in (
        (socket.SOL_SOCKET, socket.SO_REUSEADDR, 1),
        (socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1),
        (socket.IPPROTO_TCP, socket.TCP_NODELAY, 1),
    ):
        try:
            sock.setsockopt(level, optname, value)
        except OSError:
            pass

    quickack = getattr(socket, "TCP_QUICKACK", None)
    if quickack is not None:
        try:
            sock.setsockopt(socket.IPPROTO_TCP, quickack, 1)
        except OSError:
            pass


class QemuService:
    def __init__(self) -> None:
        self.listener: socket.socket | None = None
        self.client: socket.socket | None = None
        self.qemu: subprocess.Popen[bytes] | None = None
        self.qemu_stdin_fd: int | None = None
        self.qemu_stdout_fd: int | None = None
        self.to_client = bytearray()
        self.to_qemu = bytearray()
        self.output_buffer = bytearray()
        self.buffer_limit = BUFFER_KB * 1024
        self.prompt_seen = False

    def log(self, msg: str) -> None:
        print(msg, file=sys.stderr, flush=True)

    def start_listener(self) -> None:
        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        set_socket_options(listener)

        fastopen = getattr(socket, "TCP_FASTOPEN", None)
        if fastopen is not None:
            try:
                listener.setsockopt(socket.IPPROTO_TCP, fastopen, 5)
            except OSError:
                pass

        listener.bind((HOST, PORT))
        listener.listen(16)
        listener.setblocking(False)
        self.listener = listener

    def start_qemu(self) -> None:
        cmd, boot_mode, accel = build_qemu_cmd()
        self.output_buffer.clear()
        self.to_client.clear()
        self.to_qemu.clear()
        self.prompt_seen = False

        self.qemu = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            bufsize=0,
            start_new_session=True,
        )
        assert self.qemu.stdin is not None
        assert self.qemu.stdout is not None

        self.qemu_stdin_fd = self.qemu.stdin.fileno()
        self.qemu_stdout_fd = self.qemu.stdout.fileno()
        os.set_blocking(self.qemu_stdin_fd, False)
        os.set_blocking(self.qemu_stdout_fd, False)
        self.log(
            f"[*] qemu booting: mode={boot_mode} accel={accel} machine={resolve_machine(boot_mode)}"
        )

    def stop_qemu(self) -> None:
        if self.qemu is None:
            return

        proc = self.qemu
        self.qemu = None
        self.qemu_stdin_fd = None
        self.qemu_stdout_fd = None

        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass

        try:
            proc.wait(timeout=0.5)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait(timeout=0.5)

    def close_client(self) -> None:
        if self.client is None:
            return
        try:
            self.client.close()
        finally:
            self.client = None
        self.to_client.clear()
        self.to_qemu.clear()

    def restart_guest(self) -> None:
        self.close_client()
        self.stop_qemu()
        if RESTART_DELAY > 0:
            time.sleep(RESTART_DELAY)
        self.start_qemu()

    def append_output(self, data: bytes) -> None:
        self.output_buffer += data
        overflow = len(self.output_buffer) - self.buffer_limit
        if overflow > 0:
            del self.output_buffer[:overflow]
        if not self.prompt_seen and PROMPT_MARKER in self.output_buffer:
            self.prompt_seen = True

    def queue_to_client(self, data: bytes) -> None:
        if self.client is None or not data:
            return
        self.to_client += data

    def flush_client(self) -> None:
        if self.client is None or not self.to_client:
            return
        try:
            sent = self.client.send(self.to_client)
        except (BlockingIOError, InterruptedError):
            return
        except OSError:
            self.restart_guest()
            return
        if sent > 0:
            del self.to_client[:sent]

    def flush_qemu(self) -> None:
        if self.qemu_stdin_fd is None or not self.to_qemu:
            return
        try:
            sent = os.write(self.qemu_stdin_fd, self.to_qemu)
        except BlockingIOError:
            return
        except OSError:
            self.restart_guest()
            return
        if sent > 0:
            del self.to_qemu[:sent]

    def handle_accept(self) -> None:
        if self.listener is None:
            return

        try:
            conn, _ = self.listener.accept()
        except BlockingIOError:
            return

        if self.client is not None:
            conn.close()
            return

        set_socket_options(conn)
        conn.setblocking(False)
        self.client = conn

        if self.output_buffer:
            self.queue_to_client(bytes(self.output_buffer))

    def handle_qemu_stdout(self) -> None:
        if self.qemu_stdout_fd is None:
            return

        try:
            data = os.read(self.qemu_stdout_fd, 65536)
        except BlockingIOError:
            return
        except OSError:
            self.restart_guest()
            return

        if not data:
            self.restart_guest()
            return

        self.append_output(data)
        self.queue_to_client(data)

    def handle_client_input(self) -> None:
        if self.client is None:
            return

        try:
            data = self.client.recv(65536)
        except (BlockingIOError, InterruptedError):
            return
        except OSError:
            self.restart_guest()
            return

        if not data:
            self.restart_guest()
            return

        self.to_qemu += data

    def serve(self) -> None:
        self.start_listener()
        self.start_qemu()

        while True:
            if self.qemu is not None and self.qemu.poll() is not None:
                self.restart_guest()

            read_fds: list[int] = []
            write_fds: list[int] = []

            assert self.listener is not None
            read_fds.append(self.listener.fileno())

            if self.qemu_stdout_fd is not None:
                read_fds.append(self.qemu_stdout_fd)
            if self.qemu_stdin_fd is not None and self.to_qemu:
                write_fds.append(self.qemu_stdin_fd)
            if self.client is not None:
                read_fds.append(self.client.fileno())
                if self.to_client:
                    write_fds.append(self.client.fileno())

            try:
                readable, writable, _ = select.select(read_fds, write_fds, [], 0.1)
            except InterruptedError:
                continue

            listener_fd = self.listener.fileno()
            if listener_fd in readable:
                self.handle_accept()

            if self.qemu_stdout_fd is not None and self.qemu_stdout_fd in readable:
                self.handle_qemu_stdout()

            if self.client is not None and self.client.fileno() in readable:
                self.handle_client_input()

            if self.client is not None and self.client.fileno() in writable:
                self.flush_client()

            if self.qemu_stdin_fd is not None and self.qemu_stdin_fd in writable:
                self.flush_qemu()


def main() -> int:
    try:
        service = QemuService()
        service.serve()
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 0
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
