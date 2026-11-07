# OCTA Native OS Roadmap

Goal: boot straight into OCTAVY PRISM on user-owned hardware while keeping the web build as the main development target.

| Phase | Deliverable | Status |
|---|---|---|
| N0 | Web desktop + backend | done |
| N1 | Docker Compose packaging | files provided, not tested here |
| N2 | Debian bookworm image via mkosi: systemd, cage (Wayland kiosk), Chromium `--app`, Docker running the OCTA stack | scripts in `native/` |
| N3 | UEFI: systemd-boot + unified kernel images; then Secure Boot signing with owner-enrolled keys | planned |
| N4 | VM test matrix: QEMU + OVMF for x86_64 and aarch64, run in CI with a boot smoke test (`curl localhost:3000`) | `native/test-vm.sh` |
| N5 | Recovery: read-only recovery UKI, A/B slots with systemd boot counting, DOC1 ZIP restore | design in `native/recovery/README.md` |
| N6 | Installer: guided and non-destructive by default, asks ORCHA for explicit consent before any disk write | planned |
| N7 | Hardware compatibility tracking (Bootcoder → Hardware tab) | tracker live |

## Reproduce on your own Linux host
```bash
sudo apt install mkosi qemu-system-x86 ovmf systemd-boot
# get the kit: Bootcoder → Generate build kit, then Workspace → octa-native → ZIP
cd octa-native && bash build-image.sh && bash test-vm.sh out/octa-prism.raw
```

## Safety rules (enforced in the scripts)
Output goes to `./out` only. No `dd`, `parted`, `efibootmgr`, firmware or boot-order changes. VM tests use a qcow2 overlay so the image is never modified.
