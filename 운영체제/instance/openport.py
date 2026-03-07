#!/usr/bin/env python3
import os
import sys


HOST = os.getenv("HOST", "0.0.0.0")
PORT = os.getenv("PORT", "31337")
ISO_PATH = os.getenv("ISO_PATH", "OS.iso")
MEM_MB = os.getenv("MEM_MB", "100M")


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
        f"file={ISO_PATH},if=virtio,cache=unsafe,aio=threads",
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
        "-chardev",
        f"socket,id=serial0,host={HOST},port={PORT},server=on,wait=on,nodelay=on",
        "-serial",
        "chardev:serial0",
    ]

    return cmd


def main() -> int:
    if not os.path.isfile(ISO_PATH):
        print(f"ISO not found: {ISO_PATH}", file=sys.stderr)
        return 1

    cmd = build_qemu_cmd()
    os.execvp(cmd[0], cmd)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
