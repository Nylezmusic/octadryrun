# OCTA Automated Test Results — Build 1.0

## Backend integration suite — `backend/tests/test_octa_api.py`
Run: `cd backend && REACT_APP_BACKEND_URL=<url> python -m pytest tests/test_octa_api.py -q`
Result (after fixes): **23 passed / 23**. The first run was 22/23; the failure, an unescaped regex in the DOC1 search, has been fixed.

What it covers: auth and lockout, permissions (observer and operator denials), the registry (23 components), conflict → pending list, dependencies and blocked tasks, cancelling and retrying tasks, approve and reject, VAULT (encryption, step-up reveal, approval-gated delete), DOC1 search, handoff and exports, MEMORY, the SSRF guard, the Bootcoder kit, devices, settings, self-check and source export.

## Persistence and recovery test
The backend was restarted while a 15 s task was running. After the restart the task was re-queued, completed, and had retries = 1. The number of tasks stayed the same.

## End-to-end UI test (Playwright, automated agent)
Passed:
- Login
- Window drag, resize, minimize, maximize and close
- Start menu
- MARIN → CODY real LLM run: 6 generated pytest tests passed
- ORCHESTRA conflict and dependency demo
- Approval flow
- VAULT
- DOC1 exports
- MEMORY
- NYLEZ
- Devices
- PIGGYBANK
- Registry
- Bootcoder
- AUTHORITY users
- Mobile layout at 390 px

Fixed after that run:
- The VAULT window kept re-requesting data in an endless loop when opened by a role without permission.
- New windows opened on top of the desktop icons.
- Windows were too transparent to read easily.
- The MARIN session list could not be reached on mobile.

## Built-in self-check (Settings → Run self-check)
Checks: database, AES-GCM round-trip and tamper detection, bcrypt, permission matrix, registry count, and that the gatekeeper denies the right requests. Result: 6/6 passed.
