#!/usr/bin/env bash
# Boot a Femboy OS ISO headless under QEMU/KVM + OVMF and save screenshots.
# usage: run-iso-boot.sh ISO QEMU_SYSTEM_X86_64 OVMF.fd (combined firmware) [SECONDS]
set -euo pipefail
project=$(cd "$(dirname "$0")/.." && pwd)
iso=$1 qemu=$2 ovmf=$3 wait=${4:-150}
out="$project/build/previews/boot"
scratch=$(mktemp -d /tmp/femboy-boot.XXXXXXXX)
mkdir -p "$out"
trap 'echo quit | socat - UNIX-CONNECT:"$scratch/mon.sock" >/dev/null 2>&1 || true; kill "${qemu_pid:-}" 2>/dev/null || true; rm -rf "$scratch"' EXIT
cp "$ovmf" "$scratch/code.fd"
"$qemu" -enable-kvm -cpu host -smp 4 -m 4096 -machine q35 \
  -bios "$scratch/code.fd" \
  -cdrom "$iso" -boot d -vga virtio -device qemu-xhci -device usb-tablet -device usb-kbd \
  -display none -monitor unix:"$scratch/mon.sock",server,nowait -serial none &
qemu_pid=$!
shot() { echo "screendump $scratch/$1.ppm" | socat - UNIX-CONNECT:"$scratch/mon.sock" >/dev/null; sleep 1; magick "$scratch/$1.ppm" "$out/$1.png"; echo "saved $1"; }
for t in 30 60 90; do sleep 30; shot "t$t"; done
sleep $((wait - 90 > 0 ? wait - 90 : 1)); shot final
