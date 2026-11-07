#!/usr/bin/env bash
# Boot the generated OCTA image inside an isolated QEMU virtual machine with UEFI (OVMF) firmware.
# Uses a copy-on-write overlay so the original image is never modified. No host disks are attached.
set -euo pipefail
IMG="${1:-out/octa-prism.raw}"
ARCH="{{ARCH}}"
[ -f "$IMG" ] || { echo "image not found: $IMG"; exit 1; }
qemu-img create -f qcow2 -F raw -b "$(realpath "$IMG")" out/octa-test-overlay.qcow2
if [ "$ARCH" = "x86_64" ]; then
  OVMF="/usr/share/OVMF/OVMF_CODE.fd"
  exec qemu-system-x86_64 -machine q35 -m 4096 -smp 2 -enable-kvm \
    -drive if=pflash,format=raw,readonly=on,file="$OVMF" \
    -drive file=out/octa-test-overlay.qcow2,if=virtio \
    -nic user,model=virtio,hostfwd=tcp::8080-:3000 -display gtk
else
  exec qemu-system-aarch64 -machine virt -cpu max -m 4096 -smp 2 \
    -bios /usr/share/qemu-efi-aarch64/QEMU_EFI.fd \
    -drive file=out/octa-test-overlay.qcow2,if=virtio -nic user,model=virtio -nographic
fi
