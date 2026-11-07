#!/usr/bin/env bash
# OCTA HYBRID OS — installer for Ubuntu 24.04 x86_64 (also any Linux host with Docker, e.g. a Minisforum mini-PC).
# Uses Docker Compose only. It does NOT install packages, change system configuration, partitions, firmware, EFI or boot order.
set -euo pipefail
cd "$(dirname "$0")/.."
PORT="${OCTA_PORT:-8080}"

command -v docker >/dev/null 2>&1 || { echo "Docker Engine is required: https://docs.docker.com/engine/install/ubuntu/"; exit 1; }
docker compose version >/dev/null 2>&1 || { echo "Docker Compose v2 plugin is required (docker compose)."; exit 1; }

if [ ! -f .env ]; then
  hex() { openssl rand -hex 32 2>/dev/null || python3 -c "import secrets;print(secrets.token_hex(32))"; }
  PW="$(openssl rand -base64 24 2>/dev/null | tr -dc 'A-Za-z0-9' | head -c 20 || python3 -c "import secrets;print(secrets.token_urlsafe(15))")"
  sed -e "s|^JWT_SECRET=.*|JWT_SECRET=$(hex)|" -e "s|^VAULT_MASTER_KEY=.*|VAULT_MASTER_KEY=$(hex)|" \
      -e "s|^ADMIN_PASSWORD=.*|ADMIN_PASSWORD=${PW}|" -e "s|^CORS_ORIGINS=.*|CORS_ORIGINS=http://localhost:${PORT}|" .env.example > .env
  chmod 600 .env
  echo "Created .env with fresh secrets. ORCHA login: $(grep ^ADMIN_EMAIL .env | cut -d= -f2) / ${PW}"
  echo "Store this password now. Back up VAULT_MASTER_KEY from .env — VAULT data cannot be recovered without it."
fi

OCTA_PORT="$PORT" docker compose up -d --build
echo "Waiting for health check..."
for i in $(seq 1 90); do
  if curl -fsS "http://localhost:${PORT}/api/health" >/dev/null 2>&1; then break; fi
  sleep 2
done
curl -fsS "http://localhost:${PORT}/api/health" && echo
docker compose exec -T backend python /opt/octa/scripts/selftest.py --base http://localhost:8001 --env /dev/null \
  || { echo "Self-test reported failures (see above)."; exit 1; }
echo "OCTAVY PRISM is running at http://localhost:${PORT}"
