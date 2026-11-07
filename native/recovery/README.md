# OCTA Recovery Environment (plan)

1. A second, read-only `octa-recovery` UKI (unified kernel image) entry in systemd-boot.
2. Boots to a minimal initramfs shell + `octa-recover` TUI.
3. Functions: restore last DOC1 export (ZIP), reset ORCHA password, roll back to the previous A/B image slot, run `fsck`.
4. A/B image slots so failed updates fall back automatically (systemd-boot boot counting).

Status: design only — not implemented.
