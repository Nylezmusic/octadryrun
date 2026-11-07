# OCTA HYBRID OS — OCTAVY PRISM (v1.0.0-build1, Experimental Build 1.0)

Owner: NYLEZ / ORCHA. A modular AI operating environment: a web desktop (PRISM), a FastAPI backend that really orchestrates tasks, specialised workers, persistent MEMORY and DOC1 continuity, a security foundation, and a native-OS build track. It runs fully self-hosted with a local OpenAI-compatible model (for example Ollama). No Emergent services are required.

```
ORCHA → MARIN → ORCHESTRA → AUTHORITY/GATEKEEPER → WORKER → (UNIVERSAL EXECUTOR) → DOC1 → MARIN
```

## Quick start
| Platform | Command | Guide |
|---|---|---|
| Ubuntu 24.04 x86_64 / Minisforum Linux | `bash scripts/install.sh` | `docs/INSTALL_UBUNTU.md` |
| Windows 11 (Docker Desktop) | `powershell -ExecutionPolicy Bypass -File scripts\install.ps1` | `docs/INSTALL_WINDOWS.md` |

The installers:
- generate `.env` with random secrets
- build and start MongoDB, the backend and nginx+frontend
- wait for `/api/health`
- run `scripts/selftest.py`

Then open http://localhost:8080.

Verify the files with `sha256sum -c SHA256SUMS.txt`.

## Layout
| Path | Contents |
|---|---|
| `backend/core.py` | Identity (JWT), AUTHORITY (RBAC), audit, DOC1 logger, WebSocket hub, VAULT crypto |
| `backend/registry.py` | 23-component registry |
| `backend/llm.py` | AI adapters: OpenAI-compatible, native Ollama, optional Emergent |
| `backend/workers.py` | Workers and validation sandbox |
| `backend/orchestra.py` | Scheduler: locks, pending list, dependencies, approvals, retries, recovery |
| `backend/migrate.py` | MongoDB migrations (schema v2), owner seeding |
| `backend/server.py` | REST `/api/*`, WebSocket `/api/ws`, `/api/health` |
| `backend/tests/` | Automated integration test suite (pytest) |
| `frontend/` | React desktop (14 apps), PWA, `nginx.conf` |
| `native/` | Bootcoder kit: mkosi UEFI image, QEMU/OVMF VM test, recovery plan |
| `docker/`, `docker-compose.yml` | Container build and deployment |
| `scripts/` | `install.sh`, `install.ps1`, `selftest.py`, `seed_sample.py`, `reset_owner_password.py`, `make_release.py` |
| `docs/` | `ARCHITECTURE.md`, `API.md`, `openapi.json`, `SCHEMA.md`, `STATUS.md`, `HANDOFF.md`, `NATIVE_ROADMAP.md`, `TEST_RESULTS.md`, `GITHUB.md` |

## Configuration (`.env`)
See `.env.example`.

**Required**
- `JWT_SECRET`
- `VAULT_MASTER_KEY` — back it up; vault secrets cannot be recovered without it
- `ADMIN_EMAIL` and `ADMIN_PASSWORD`
- `MONGO_URL` and `DB_NAME`
- `CORS_ORIGINS`

**AI provider**
- Set `OCTA_AI_PROVIDER=openai-compatible`.
- Set `OPENAI_COMPAT_BASE_URL` and `OPENAI_COMPAT_MODEL`.
- Optional: `OPENAI_COMPAT_API_KEY`. It stays server-side only.

## Development
```bash
cd backend && python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements-portable.txt
cp ../.env.example .env   # fill in values; MONGO_URL=mongodb://localhost:27017
uvicorn server:app --reload --port 8001
cd ../frontend && yarn install && REACT_APP_BACKEND_URL=http://localhost:8001 yarn start
OCTA_TEST_URL=http://localhost:8001 ADMIN_EMAIL=... ADMIN_PASSWORD=... python -m pytest backend/tests -q
```

For the truthful status, see `docs/STATUS.md`. For the handoff, see `docs/HANDOFF.md`.
