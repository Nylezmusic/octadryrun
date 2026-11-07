# OCTA Automated Test Results — v1.0.0-build1

Legend:
- **PASS**: executed and passed
- **SKIP**: executed but skipped by design
- **NOT PERFORMED**: could not be run in the build environment

## A. Independent release validation
Run on the staged release copy, in a fresh Python venv, with **no Emergent packages** installed: `import emergentintegrations` fails, as intended. Separate database `octa_release_validation`, freshly generated secrets.

| Check | Result | Evidence |
|---|---|---|
| All required source files present | PASS | staged tree + `SHA256SUMS.txt` manifest |
| Backend dependencies install (`requirements-portable.txt`, fresh venv) | PASS | pip exit 0 |
| Frontend dependencies install (no Emergent packages, lockfile regenerated) | PASS | `yarn install` succeeded; lockfile contains 0 `emergentbase` references |
| Frontend production build (`REACT_APP_BACKEND_URL=` same-origin) | PASS | `yarn build` exit 0, 2.6 MB bundle |
| Backend starts, migrations run (schema v2), `/api/health` | PASS | `{"status":"ok","database":true,"scheduler":true,"schema_version":2}` |
| Migrations idempotent (`python migrate.py` re-run) | PASS | schema version 2, no errors |
| Sample data seeding idempotent | PASS | 6 inserted, then 0 on the second run |
| Integration suite `backend/tests` (31 tests: `test_octa_api.py` + `test_portability.py`) | **28 PASS, 3 SKIP** | Skips: the MARIN LLM test (no AI endpoint configured) and 2 release-download tests, which only apply on the host that built the release (they PASS there) |
| `scripts/selftest.py` (14 checks) | **14/14 PASS** | health, login, bad login, self-check 6/6, registry 23, conflict pending list, no simultaneous conflict, dependency order, approval gate, rejection, planned component refused, SSRF denied, DOC1 recorded |
| Task conflict protection | PASS | B was `pending_conflict` while A ran; B started only after A finished |
| Approval & security policies | PASS | `file_delete` → `awaiting_approval`; observer/operator denials; SSRF block |
| Restart recovery (backend killed with SIGKILL mid-task) | PASS | task re-queued ("Interrupted by restart; re-queued"), completed, retries = 1; task count 23 → 23 |
| MARIN → ORCHESTRA → CODY → validation → DOC1 → MARIN via **OpenAI-compatible adapter** | PASS (protocol) | Uses `scripts/mock_openai_compat.py`, a deterministic mock endpoint and **not an AI model**. Trace: MARIN, ORCHESTRA, AUTHORITY, GATEKEEPER, ENGINE, CODY, UNIVERSAL_EXECUTOR (pytest 2 passed), DOC1, MARIN report |
| Shell scripts syntax (`install.sh`, native kit) | PASS | `bash -n` |
| Secret scan of the release | PASS | no live secret values or key patterns |

## B. Hosted preview (Emergent) with real LLM (GPT-6 Luna)
Portability iteration UI test, all PASS: the MARIN → CODY "strutil" chain COMPLETED with runtime tests PASSED (4 passed); conflict demo; approval flow; switching Settings to the OpenAI-compatible provider and back; release download SHA-256 match; health endpoint. The `/api/ws` JWT is now redacted in server logs (`token=[REDACTED]`). Earlier iteration: real-LLM chain verified with 6 generated pytest tests passed, and the full UI flow test passed.

## C. Not performed (environment limits)
| Check | Status | Reason / how to run |
|---|---|---|
| `docker compose up --build` | NOT PERFORMED | Docker is not available in the build container. Run `scripts/install.sh` |
| Windows 11 / `install.ps1` | NOT PERFORMED | No Windows host or PowerShell available |
| Ubuntu 24.04 bare metal / Minisforum hardware | NOT PERFORMED | Container OS only; the Ubuntu path is covered by the Docker scripts |
| Real local model (Ollama) | NOT PERFORMED | No Ollama server here; the protocol is verified with the mock endpoint |
| Bootable image / VM boot | NOT PERFORMED | No mkosi or qemu available |
