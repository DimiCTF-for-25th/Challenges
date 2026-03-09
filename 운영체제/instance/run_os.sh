#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

ISO="${ISO:-$SCRIPT_DIR/your_os.iso}"
MEM_MB="${MEM_MB:-100M}"
QEMU_BIN="${QEMU_BIN:-qemu-system-x86_64}"
PYTHON_BIN="${PYTHON_BIN:-python3}"
MODE="${MODE:-tcp}"
HOST="${HOST:-127.0.0.1}"
PORT="${PORT:-1234}"
NC_BIN="${NC_BIN:-nc}"

if [[ ! -f "$ISO" ]]; then
  echo "[!] ISO not found: $ISO" >&2
  exit 1
fi

if [[ "$MODE" == "stdio" ]]; then
  if [[ ! -t 0 || ! -t 1 ]]; then
    echo "[!] MODE=stdio requires an interactive terminal." >&2
    exit 1
  fi

  exec "$QEMU_BIN" \
    -m "$MEM_MB" \
    -nographic \
    -monitor none \
    -cdrom "$ISO" \
    -boot d
fi

if [[ "$MODE" != "tcp" ]]; then
  echo "[!] unsupported MODE: $MODE (expected: tcp or stdio)" >&2
  exit 1
fi

if ! command -v "$NC_BIN" >/dev/null 2>&1; then
  echo "[!] nc not found: $NC_BIN" >&2
  exit 1
fi

cleanup() {
  if [[ -n "${server_pid:-}" ]] && kill -0 "$server_pid" 2>/dev/null; then
    kill "$server_pid" 2>/dev/null || true
    wait "$server_pid" 2>/dev/null || true
  fi
}

trap cleanup EXIT INT TERM

echo "[*] starting local bridge on ${HOST}:${PORT} in background"

env \
  HOST="$HOST" \
  PORT="$PORT" \
  MEM_MB="$MEM_MB" \
  QEMU_BIN="$QEMU_BIN" \
  ISO_PATH="$ISO" \
  "$PYTHON_BIN" "$SCRIPT_DIR/openport.py" &
server_pid=$!

sleep 0.2

echo "[*] connecting with: ${NC_BIN} ${HOST} ${PORT}"
"$NC_BIN" "$HOST" "$PORT"
