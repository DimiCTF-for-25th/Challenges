#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

ISO="${ISO:-$SCRIPT_DIR/your_os.iso}"
MEM_MB="${MEM_MB:-100M}"
QEMU_BIN="${QEMU_BIN:-qemu-system-x86_64}"

if [[ ! -f "$ISO" ]]; then
  echo "[!] ISO not found: $ISO" >&2
  exit 1
fi

exec "$QEMU_BIN" \
  -m "$MEM_MB" \
  -display none \
  -monitor none \
  -serial stdio \
  -cdrom "$ISO" \
  -boot d
