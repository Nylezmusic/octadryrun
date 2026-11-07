# OCTA HYBRID OS — OCTAVY PRISM (Experimental Build 1.0)

Owner: NYLEZ / ORCHA. A modular AI operating environment: web desktop (PRISM), FastAPI backend with real task orchestration, specialised workers, persistent memory + DOC1 continuity, security foundation, and a native-OS build track.

```
ORCHA → MARIN → ORCHESTRA → AUTHORITY/GATEKEEPER → WORKER → (UNIVERSAL EXECUTOR) → DOC1 → MARIN
```

## Layout
| Path | Contents |
|---|---|
| `backend/core.py` | DB, JWT identity, RBAC (AUTHORITY), audit, DOC1 logger, WebSocket hub, VAULT crypto |
| `backend/registry.py` | 23-component registry (status, capabilities, permissions, contracts) |
| `backend/llm.py` | Provider adapters: OpenAI / Anthropic / Gemini (Emergent key) + self-hosted Ollama |
| `backend/workers.py` | Workers + validation sandbox |
| `backend/orchestra.py` | Scheduler: locks, pending list, dependencies, approvals, retries, recovery |
| `backend/server.py` | REST `/api/*`, WebSocket `/api/ws`, seeding |
| `frontend/src/components/os` | Desktop shell, window manager, taskbar, start menu, login |
| `frontend/src/components/apps` | 14 desktop apps |
| `native/` | Bootcoder kit (mkosi, image build, QEMU/OVMF test, recovery plan) |
| `docs/` | `API.md`, `SCHEMA.md`, `STATUS.md`, `NATIVE_ROADMAP.md`, `TEST_RESULTS.md` |

## Install (self-hosted)
Requirements: Python 3.11+, Node 20 + yarn, MongoDB 6+.
```bash
cd backend && pip install -r requirements.txt && cp .env.example .env   # fill values
uvicorn server:app --host 0.0.0.0 --port 8001
cd ../frontend && echo "REACT_APP_BACKEND_URL=http://localhost:8001" > .env && yarn install && yarn start
```
Or `docker compose up` (see `docker-compose.yml`, `docker/`).

### Backend environment
| Key | Purpose |
|---|---|
| `MONGO_URL`, `DB_NAME` | MongoDB |
| `CORS_ORIGINS` | Allowed origins |
| `JWT_SECRET` | 64 hex chars |
| `VAULT_MASTER_KEY` | 64 hex chars (AES-256 key) — losing it makes VAULT unrecoverable |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD` | ORCHA owner, seeded on first boot only |
| `EMERGENT_LLM_KEY` | Optional (Emergent adapters). Use Ollama to run without it |

Generate secrets: `python -c "import secrets;print(secrets.token_hex(32))"`.

## Provider independence
Settings → AI provider → Ollama, set URL + model (must be reachable from the backend).

## PWA
Manifest + service worker (production builds). Settings → *Install as app*.

Truthful status: `docs/STATUS.md`.
