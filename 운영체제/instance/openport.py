#!/usr/bin/env python3
import os
import select
import socket
import subprocess
import sys


HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "31337"))
ISO_PATH = os.getenv("ISO_PATH", "OS.iso")
MEM_MB = os.getenv("MEM_MB", "100M")
BUFSIZE = 65536


def have_kvm() -> bool:
    return os.access("/dev/kvm", os.R_OK | os.W_OK)


def build_qemu_cmd() -> list[str]:
    cmd = ["qemu-system-x86_64"]

    if have_kvm():
        cmd += ["-machine", "pc,accel=kvm,acpi=off", "-cpu", "host"]
    else:
        cmd += ["-machine", "pc,accel=tcg,acpi=off", "-cpu", "qemu64"]

    cmd += [
        "-drive",
        f"file={ISO_PATH},if=virtio,cache=writeback,aio=threads",
        "-m",
        MEM_MB,
        "-snapshot",
        "-boot",
        "menu=off",
        "-nodefaults",
        "-display",
        "none",
        "-monitor",
        "none",
        "-parallel",
        "none",
        "-serial",
        "stdio",
    ]
    return cmd


def set_low_latency(sock: socket.socket) -> None:
    sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    if hasattr(socket, "TCP_QUICKACK"):
        try:
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_QUICKACK, 1)
        except OSError:
            pass


def main() -> int:
    qemu = subprocess.Popen(
        build_qemu_cmd(),
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        bufsize=0,
    )

    assert qemu.stdin is not None
    assert qemu.stdout is not None
    assert qemu.stderr is not None

    qemu_out_fd = qemu.stdout.fileno()
    qemu_err_fd = qemu.stderr.fileno()
    qemu_in_fd = qemu.stdin.fileno()

    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((HOST, PORT))
    srv.listen(1)
    srv.setblocking(False)

    conn = None
    pending = bytearray()
    qemu_err = bytearray()

    try:
        while True:
            read_set = [srv.fileno(), qemu_out_fd, qemu_err_fd]
            if conn is not None:
                read_set.append(conn.fileno())

            readable, _, _ = select.select(read_set, [], [], 0.05)

            if srv.fileno() in readable and conn is None:
                conn, _addr = srv.accept()
                set_low_latency(conn)
                conn.setblocking(True)
                if pending:
                    conn.sendall(pending)
                    pending.clear()

            if qemu_out_fd in readable:
                data = os.read(qemu_out_fd, BUFSIZE)
                if not data:
                    break
                if conn is None:
                    pending.extend(data)
                else:
                    conn.sendall(data)

            if qemu_err_fd in readable:
                data = os.read(qemu_err_fd, BUFSIZE)
                if data:
                    qemu_err.extend(data)

            if conn is not None and conn.fileno() in readable:
                try:
                    data = conn.recv(BUFSIZE)
                except ConnectionResetError:
                    break
                if not data:
                    break
                os.write(qemu_in_fd, data)

            if qemu.poll() is not None:
                break

    finally:
        if conn is not None:
            try:
                conn.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            conn.close()

        srv.close()

        try:
            qemu.stdin.close()
        except OSError:
            pass
        try:
            qemu.stdout.close()
        except OSError:
            pass
        try:
            qemu.stderr.close()
        except OSError:
            pass

        if qemu.poll() is None:
            qemu.terminate()
            try:
                qemu.wait(timeout=1)
            except subprocess.TimeoutExpired:
                qemu.kill()
                qemu.wait(timeout=1)

    if qemu.returncode not in (0, None) and not pending and qemu_err:
        sys.stderr.write(qemu_err.decode(errors="ignore"))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
