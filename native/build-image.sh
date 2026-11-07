#!/usr/bin/env bash
# OCTA native build kit — builds a Linux rootfs + UEFI disk image for OCTA PRISM ({{ARCH}}).
# SAFETY: writes ONLY to ./out inside the current directory. Never touches physical disks, partitions, firmware or boot order.
set -euo pipefail
ARCH="{{ARCH}}"
HOSTNAME_OCTA="{{HOSTNAME}}"
OUT="$(pwd)/out"
mkdir -p "$OUT"

need() { command -v "$1" >/dev/null 2>&1 || { echo "missing tool: $1"; exit 1; }; }
need mkosi

case "$ARCH" in
  x86_64) MKOSI_ARCH=x86-64 ;;
  aarch64) MKOSI_ARCH=arm64 ;;
  *) echo "unsupported arch"; exit 1 ;;
esac

echo "[bootcoder] building OCTA image for $ARCH (hostname: $HOSTNAME_OCTA)"
mkosi --directory "$(dirname "$0")" --architecture "$MKOSI_ARCH" --hostname "$HOSTNAME_OCTA" \
      --output-directory "$OUT" --output octa-prism --force build
echo "[bootcoder] image written to $OUT/octa-prism.raw (a regular file, not a device)"
