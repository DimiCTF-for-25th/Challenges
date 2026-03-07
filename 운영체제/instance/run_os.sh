#!/usr/bin/env bash
set -euo pipefail

ISO="${ISO:-your_os.iso}"
MEM_MB="${MEM_MB:-100M}"

if [[ ! -f "$ISO" ]]; then
  echo "[!] ISO not found: $ISO" >&2
  exit 1
fi

QEMU_ARGS=(
  -drive "file=$ISO,if=virtio,cache=writeback,aio=threads"
  -m "$MEM_MB"
  -snapshot
  -boot menu=off
  -nodefaults
  -display none
  -monitor none
  -parallel none
  -serial stdio
)

if [[ -r /dev/kvm && -w /dev/kvm ]]; then
  QEMU_ARGS=(
    -machine "pc,accel=kvm,acpi=off"
    -cpu host
    "${QEMU_ARGS[@]}"
  )
  echo "[*] accelerator: kvm"
else
  QEMU_ARGS=(
    -machine "pc,accel=tcg,acpi=off"
    -cpu qemu64
    "${QEMU_ARGS[@]}"
  )
  echo "[*] accelerator: tcg"
fi

exec qemu-system-x86_64 "${QEMU_ARGS[@]}"
