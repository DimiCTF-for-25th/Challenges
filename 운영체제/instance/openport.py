#!/usr/bin/env python3
import os
import re
import socket
import subprocess
import sys
import termios
import threading
import time

HOST = "0.0.0.0"
PORT = 31337
BUFSIZE = 65536  # 64 KiB
KVM_PATH = "/dev/kvm"


def build_qemu_cmd():
    machine = "pc,acpi=off"
    cpu = "qemu64"

    if os.access(KVM_PATH, os.R_OK | os.W_OK):
        machine = "pc,accel=kvm,acpi=off,hpet=off,graphics=off,vmport=off"
        cpu = "host"

    return [
        "qemu-system-x86_64",
        "-machine", machine,
        "-drive", "file=OS.iso,if=virtio,format=raw,cache=writeback,aio=threads",
        "-m", "100M",
        "-cpu", cpu,
        "-vga", "none",
        "-snapshot",
        "-boot", "menu=off",
        "-nodefaults",
        "-nographic",
        "-serial", "pty",
    ]


def open_server():
    # Listen first so clients finish the TCP handshake immediately while QEMU boots.
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((HOST, PORT))
    srv.listen(socket.SOMAXCONN)
    return srv


def start_qemu():
    return subprocess.Popen(
        build_qemu_cmd(),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )


def wait_for_pty(proc):
    qemu_lines = []
    for line in proc.stdout:
        qemu_lines.append(line.rstrip())
        if len(qemu_lines) > 20:
            qemu_lines.pop(0)

        match = re.search(r"/dev/pts/\d+", line)
        if match:
            return match.group()

    rc = proc.poll()
    print("QEMU exited?", rc, file=sys.stderr)
    print("=== QEMU output ===", file=sys.stderr)
    for line in qemu_lines:
        print(line, file=sys.stderr)
    raise SystemExit("PTY not found")


def open_pty(pty_path):
    pty_fd = os.open(pty_path, os.O_RDWR | os.O_NOCTTY)

    attrs = termios.tcgetattr(pty_fd)
    attrs[3] &= ~(termios.ICANON | termios.ECHO)
    attrs[6][termios.VMIN] = 1
    attrs[6][termios.VTIME] = 0
    termios.tcsetattr(pty_fd, termios.TCSANOW, attrs)

    if hasattr(os, "set_blocking"):
        os.set_blocking(pty_fd, True)

    return pty_fd


srv = open_server()
p = start_qemu()
pty_fd = open_pty(wait_for_pty(p))

if p.stdout is not None:
    p.stdout.close()

conn, _ = srv.accept()
srv.close()

conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
conn.setblocking(True)

stop_event = threading.Event()


def pty_to_sock():
    try:
        while not stop_event.is_set():
            data = os.read(pty_fd, BUFSIZE)
            if not data:
                break
            conn.sendall(data)
    except (BrokenPipeError, ConnectionResetError, OSError):
        pass
    finally:
        stop_event.set()


def sock_to_pty():
    try:
        while not stop_event.is_set():
            data = conn.recv(BUFSIZE)
            if not data:
                break
            os.write(pty_fd, data)
    except (BrokenPipeError, ConnectionResetError, OSError):
        pass
    finally:
        stop_event.set()


t1 = threading.Thread(target=pty_to_sock, daemon=True)
t2 = threading.Thread(target=sock_to_pty, daemon=True)
t1.start()
t2.start()

while not stop_event.is_set():
    if p.poll() is not None:
        stop_event.set()
        break
    time.sleep(0.1)

try:
    conn.close()
finally:
    os.close(pty_fd)
