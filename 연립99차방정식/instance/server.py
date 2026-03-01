import os
import socketserver
import subprocess
import sys
import threading
import time


HOST = "0.0.0.0"
PORT = int(os.environ.get("PORT", "1337"))
CHALL = [sys.executable, "-u", "/app/chall.py"]


class ChallengeHandler(socketserver.BaseRequestHandler):
    def handle(self):
        proc = subprocess.Popen(
            CHALL,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            bufsize=0,
        )

        def proc_to_sock():
            try:
                while True:
                    chunk = os.read(proc.stdout.fileno(), 4096)
                    if not chunk:
                        break
                    self.request.sendall(chunk)
            except Exception:
                pass

        def sock_to_proc():
            try:
                while True:
                    chunk = self.request.recv(4096)
                    if not chunk:
                        break
                    proc.stdin.write(chunk)
                    proc.stdin.flush()
            except Exception:
                pass
            finally:
                try:
                    proc.stdin.close()
                except Exception:
                    pass

        t1 = threading.Thread(target=proc_to_sock, daemon=True)
        t2 = threading.Thread(target=sock_to_proc, daemon=True)
        t1.start()
        t2.start()

        while proc.poll() is None and t1.is_alive() and t2.is_alive():
            time.sleep(0.05)

        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=1)
            except Exception:
                proc.kill()


class ThreadedTCPServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True


def main():
    with ThreadedTCPServer((HOST, PORT), ChallengeHandler) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()

