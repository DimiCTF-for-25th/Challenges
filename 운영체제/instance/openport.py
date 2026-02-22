#!/usr/bin/env python3
import os
import subprocess
import re
import termios
import socket
import threading
import time
import sys

cmd = [
    "qemu-system-x86_64",
    "-drive", "file=OS.iso,if=virtio,cache=writeback,aio=threads",
    "-m", "100M",
    "-cpu", "qemu64",
    "-vga", "none",
    "-snapshot",
    "-boot", "menu=off",
    "-nodefaults",
    "-nographic",
    "-no-acpi",
    "-serial", "pty",
]

p = subprocess.Popen(
    cmd,
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True,
    bufsize=1
)

pty_path = None
# 빠르게 PTY 경로 잡기 (qemu 출력에서)
for line in p.stdout:
    m = re.search(r"/dev/pts/\d+", line)
    if m:
        pty_path = m.group()
        break

if not pty_path:
    rc = p.poll()
    print("QEMU exited?", rc, file=sys.stderr)
    print("=== QEMU output ===", file=sys.stderr)
    print("".join(line[-50:]), file=sys.stderr)
    raise SystemExit("PTY not found")

# --- open PTY (blocking mode for efficient reads) ---
pty_fd = os.open(pty_path, os.O_RDWR | os.O_NOCTTY)

# termios 설정 (원래대로 유지하되 canonical/echo 비활성화)
attrs = termios.tcgetattr(pty_fd)
attrs[3] &= ~(termios.ICANON | termios.ECHO)
attrs[6][termios.VMIN]  = 1
attrs[6][termios.VTIME] = 0
termios.tcsetattr(pty_fd, termios.TCSANOW, attrs)

# Ensure blocking mode on FD (threads will block efficiently)
if hasattr(os, "set_blocking"):
    os.set_blocking(pty_fd, True)
else:
    flags = fcntl.fcntl(pty_fd, fcntl.F_GETFL)
    flags &= ~os.O_NONBLOCK
    fcntl.fcntl(pty_fd, fcntl.F_SETFL, flags)

# --- TCP server ---
HOST = "0.0.0.0"
PORT = 13378
srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
srv.bind((HOST, PORT))
srv.listen(1)


ip, port = srv.getsockname()

print(f"[*] Listening on {ip}:{port}", file=sys.stderr)
print(f"[*] Connect with: nc {ip if ip != '0.0.0.0' else 'localhost'} {port}",
      file=sys.stderr)

conn = None
try:
    conn, addr = srv.accept()
    print("[*] nc connected from", addr, file=sys.stderr)
    # disable Nagle -> lower latency for small writes
    conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    conn.setblocking(True)

    BUFSIZE = 65536  # 64 KiB

    stop_event = threading.Event()

    def pty_to_sock():
        try:
            while not stop_event.is_set():
                data = os.read(pty_fd, BUFSIZE)
                if not data:
                    # EOF on PTY
                    break
                # sendall blocks until all bytes are sent
                conn.sendall(data)
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            stop_event.set()

    def sock_to_pty():
        try:
            while not stop_event.is_set():
                data = conn.recv(BUFSIZE)
                if not data:
                    # connection closed
                    break
                os.write(pty_fd, data)
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            stop_event.set()

    t1 = threading.Thread(target=pty_to_sock, daemon=True)
    t2 = threading.Thread(target=sock_to_pty, daemon=True)
    t1.start()
    t2.start()

    # 모니터: qemu 프로세스가 끝나거나 연결이 끊기면 종료
    while not stop_event.is_set():
        if p.poll() is not None:
            # QEMU exited
            stop_event.set()
            break
        time.sleep(0.1)

except KeyboardInterrupt:
    pass
finally:
    stop_event.set()
    try:
        if conn:
            conn.shutdown(socket.SHUT_RDWR)
            conn.close()
    except Exception:
        pass
    srv.close()
    try:
        os.close(pty_fd)
    except Exception:
        pass
    if p.poll() is None:
        p.terminate()
        try:
            p.wait(timeout=1)
        except Exception:
            p.kill()
