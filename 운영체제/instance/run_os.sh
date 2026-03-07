#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

ISO="${ISO:-$SCRIPT_DIR/your_os.iso}"
KERNEL32="${KERNEL32:-$SCRIPT_DIR/iso/kernel_x86.bin}"
KERNEL64="${KERNEL64:-$SCRIPT_DIR/iso/kernel_x64.bin}"
BOOT_MODE="${BOOT_MODE:-auto}"
MEM_MB="${MEM_MB:-100M}"
QEMU_BIN="${QEMU_BIN:-qemu-system-x86_64}"
QEMU_MACHINE="${QEMU_MACHINE:-}"

have_kvm() {
  (: <>/dev/kvm) >/dev/null 2>&1
}

if [[ -n "$QEMU_MACHINE" ]]; then
  MACHINE="$QEMU_MACHINE"
elif [[ "$BOOT_MODE" == "direct" || ( "$BOOT_MODE" == "auto" && -f "$KERNEL32" && -f "$KERNEL64" ) ]]; then
  MACHINE="isapc"
else
  MACHINE="pc"
fi

if have_kvm; then
  ACCEL="kvm"
  CPU="host"
else
  ACCEL="tcg"
  CPU="qemu64"
fi

if [[ "$MACHINE" == "pc" ]]; then
  MACHINE_ARG="pc,accel=$ACCEL,acpi=off,vmport=off"
else
  MACHINE_ARG="$MACHINE,accel=$ACCEL"
fi

QEMU_ARGS=(
  -machine "$MACHINE_ARG"
  -cpu "$CPU"
  -m "$MEM_MB"
  -nodefaults
  -no-user-config
  -display none
  -monitor none
  -parallel none
  -serial stdio
)

resolve_boot_mode() {
  case "$BOOT_MODE" in
    auto)
      if [[ -f "$KERNEL32" && -f "$KERNEL64" ]]; then
        echo "direct"
      elif [[ -f "$ISO" ]]; then
        echo "iso"
      else
        echo "[!] neither direct boot kernels nor ISO found" >&2
        exit 1
      fi
      ;;
    direct)
      if [[ ! -f "$KERNEL32" || ! -f "$KERNEL64" ]]; then
        echo "[!] direct boot requires $KERNEL32 and $KERNEL64" >&2
        exit 1
      fi
      echo "direct"
      ;;
    iso)
      if [[ ! -f "$ISO" ]]; then
        echo "[!] ISO not found: $ISO" >&2
        exit 1
      fi
      echo "iso"
      ;;
    *)
      echo "[!] unsupported BOOT_MODE: $BOOT_MODE" >&2
      exit 1
      ;;
  esac
}

MODE="$(resolve_boot_mode)"

if [[ "$MODE" == "direct" ]]; then
  QEMU_ARGS+=(
    -kernel "$KERNEL32"
    -initrd "$KERNEL64"
  )
else
  QEMU_ARGS+=(
    -drive "file=$ISO,if=virtio,cache=unsafe,aio=threads,readonly=on"
    -boot menu=off
  )
fi

echo "[*] accelerator: $ACCEL"
echo "[*] boot mode: $MODE"
echo "[*] machine: $MACHINE"

exec "$QEMU_BIN" "${QEMU_ARGS[@]}"
