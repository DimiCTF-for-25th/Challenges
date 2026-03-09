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
RESTART_DELAY = float(os.getenv("RESTART_DELAY", "0.05"))
QEMU_BIN = os.getenv("QEMU_BIN", "qemu-system-x86_64")
ISO_PATH = os.getenv("ISO_PATH", os.path.join(BASE_DIR, "OS.iso"))

if not os.path.isabs(ISO_PATH):
    ISO_PATH = os.path.join(BASE_DIR, ISO_PATH)


def build_qemu_cmd() -> list[str]:
    if not os.path.isfile(ISO_PATH):
        raise FileNotFoundError(f"ISO not found: {ISO_PATH}")
    return [
        QEMU_BIN,
        "-m",
        MEM_MB,
        "-display",
        "none",
        "-monitor",
        "none",
        "-serial",
        "stdio",
        "-cdrom",
        ISO_PATH,
        "-boot",
        "d",
    ]


def stop_qemu(proc: subprocess.Popen[bytes]) -> None:
    if proc.poll() is not None:
        return
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    try:
        proc.wait(timeout=0.5)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.wait(timeout=0.5)


def handle_client(conn: socket.socket) -> None:
    proc = subprocess.Popen(
        build_qemu_cmd(),
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        bufsize=0,
        start_new_session=True,
    )
    assert proc.stdin is not None
    assert proc.stdout is not None

    qemu_in = proc.stdin.fileno()
    qemu_out = proc.stdout.fileno()

    try:
        while True:
            if proc.poll() is not None:
                break

            readable, _, _ = select.select([conn, qemu_out], [], [], 0.1)

            if conn in readable:
                data = conn.recv(65536)
                if not data:
                    break
                os.write(qemu_in, data)

            if qemu_out in readable:
                data = os.read(qemu_out, 65536)
                if not data:
                    break
                conn.sendall(data)
    except OSError:
        pass
    finally:
        stop_qemu(proc)
        conn.close()


def serve() -> None:
    with socket.create_server((HOST, PORT), reuse_port=False) as listener:
        while True:
            conn, _ = listener.accept()
            handle_client(conn)
            if RESTART_DELAY > 0:
                time.sleep(RESTART_DELAY)


def main() -> int:
    try:
        serve()
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
