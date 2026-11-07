#!/usr/bin/env bash
# Runs inside the image chroot during mkosi build. Installs OCTA services as systemd units.
set -euo pipefail
cat > /etc/systemd/system/octa-backend.service <<'UNIT'
[Unit]
Description=OCTA HYBRID OS backend (docker compose)
After=network-online.target docker.service
Requires=docker.service
[Service]
WorkingDirectory=/opt/octa
ExecStart=/usr/bin/docker compose up
ExecStop=/usr/bin/docker compose down
Restart=on-failure
[Install]
WantedBy=multi-user.target
UNIT
cat > /etc/systemd/system/octa-kiosk.service <<'UNIT'
[Unit]
Description=OCTA PRISM kiosk desktop
After=octa-backend.service
[Service]
User=octa
Environment=XDG_RUNTIME_DIR=/run/user/1000
ExecStart=/usr/bin/cage -- /usr/bin/chromium --kiosk --app=http://localhost:3000
Restart=always
[Install]
WantedBy=graphical.target
UNIT
id octa >/dev/null 2>&1 || useradd -m -u 1000 octa
systemctl enable octa-backend.service octa-kiosk.service
