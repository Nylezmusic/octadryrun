# DOC1 HANDOFF — OCTA HYBRID OS Build 1.0 (v1.0.0-build1)

Prepared by: DOC1 continuity engine (release handoff) · For: ORCHA (NYLEZ)

## 1. What exists and works
- **Desktop (PRISM)**
  - Login and a window manager: drag, resize, minimize, maximize, close.
  - Start menu, taskbar with live status, PWA.
  - 14 apps: MARIN, ORCHESTRA, Registry, Workspace, Security Center, VAULT, DOC1, MEMORY, NYLEZ, CREATE5, PIGGYBANK, Bootcoder, Devices, Settings.
- **Pipeline**: the full MARIN → ORCHESTRA → AUTHORITY/GATEKEEPER → CODY → validation → DOC1 → MARIN chain runs with a real LLM.
  - CODY output gets a syntax check.
  - The generated pytest tests run under CPU and memory limits.
- **ORCHESTRA**
  - Locks, pending list, dependencies and approvals.
  - Cancelling (including running tasks), automatic and manual retries.
  - Recovery after a restart: interrupted tasks are re-queued.
- **Security**
  - bcrypt passwords and JWT sessions.
  - Three roles (orcha, operator, observer) enforced server-side.
  - Login lockout, audit log, step-up re-authentication, SSRF guard.
  - Approval gates for deleting files and vault secrets.
  - Approval re-runs the gatekeeper checks.
- **VAULT**: AES-256-GCM, with the secret name bound as associated data.
- **DOC1**: logs typed by kind, documents, handoffs, TXT/JSON/ZIP export.
- **AI providers**: OpenAI-compatible (Ollama /v1, LM Studio, vLLM, OpenAI), native Ollama, and an optional Emergent adapter.
- **Operations**
  - `/api/health` endpoint.
  - Migrations with a schema version (v2).
  - Docker Compose with health checks.
  - Install scripts (Ubuntu, Windows), a self-test, sample data and a SHA-256 manifest.

## 2. Limitations (be aware)
- Code-test sandbox:
  - It uses rlimits plus a static blocklist. That is **not** a security boundary: there is no network or filesystem namespace isolation.
  - Run OCTA only on hosts you trust.
- WebSocket events go to every authenticated client. This is fine for a single owner; scope them per user before going multi-tenant.
- JWT is stored in localStorage, with Bearer auth and no cookies. A strict CSP is recommended in production.
- Token usage numbers are estimates (characters ÷ 4).
- The memory search is keyword-based, not vector embeddings.
- Single-process scheduler: run **one** backend replica. Locks live in memory and are mirrored to the `locks` collection only for display.
- Voice depends on the browser's Web Speech API.
- No bootable image has been built or booted. Bootcoder scripts are only syntax-checked.
- The frontend is JavaScript, not TypeScript.

## 3. Unfinished / planned
- VISUAL BOT (image generation)
- CREATE5 PROXIES (3 isolated relays)
- MCP BRIDGE
- A container or namespace sandbox for code execution
- Vector memory
- PostgreSQL/SQLite adapter
- Native items N2–N7 (`docs/NATIVE_ROADMAP.md`): image build in CI, Secure Boot, recovery A/B slots, a non-destructive installer

## 4. How to resume development
1. `git clone` the private repo, then `cp .env.example .env` and fill it in, or run `scripts/install.sh`.
2. Backend dev: `cd backend && python -m venv .venv && . .venv/bin/activate && pip install -r requirements-portable.txt && uvicorn server:app --reload --port 8001`
3. Frontend dev: `cd frontend && yarn install && REACT_APP_BACKEND_URL=http://localhost:8001 yarn start`
4. Tests:
   - `OCTA_TEST_URL=http://localhost:8001 ADMIN_EMAIL=... ADMIN_PASSWORD=... python -m pytest backend/tests -q`
   - `python3 scripts/selftest.py --base http://localhost:8001 --env .env`
5. To add a worker: write an async function in `workers.py`, register it in `WORKERS` with its component, permission, sensitivity and lock function, then describe it in `MARIN_SYSTEM` in `server.py`.

## 5. Operational notes
- **Back up `VAULT_MASTER_KEY`.** Without it, vault secrets are unrecoverable.
- Database backup: `docker compose exec mongo mongodump --archive > octa-$(date +%F).archive`
- Owner password recovery: `cd backend && python ../scripts/reset_owner_password.py <owner-email>` (an in-app password change UI is not implemented).
