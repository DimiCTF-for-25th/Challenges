sudo apt get update
sudo apt get install qemu-system

#!/usr/bin/env bash
set -e

PORT=4444
ISO=your_os.iso

# QEMU 실행 (백그라운드)
qemu-system-x86_64 \
  -cdrom "$ISO" \
  -m 128M \
  -nographic \
  -no-acpi \
  -serial tcp:127.0.0.1:$PORT,server,nowait \
  -no-reboot \
  &

QEMU_PID=$!

# QEMU가 포트 열 때까지 대기
echo "[*] waiting for QEMU serial on port $PORT..."
while ! nc -z 127.0.0.1 $PORT; do
  sleep 0.1
done

echo "[*] connected to serial console"
echo "[*] Ctrl+] to exit nc"

# 시리얼 콘솔 접속
nc 127.0.0.1 $PORT

# nc 종료 → QEMU도 같이 종료
echo "[*] shutting down QEMU"
kill $QEMU_PID 2>/dev/null || true

