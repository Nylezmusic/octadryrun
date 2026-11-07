# PRD — OCTA HYBRID OS / OCTAVY PRISM

## Original problem statement
Build OCTA HYBRID OS (Experimental Build 1.0, owner NYLEZ/ORCHA): an AI-powered operating environment with a graphical desktop, a 23-component registry, a real execution pipeline (ORCHA → MARIN → ORCHESTRA → AUTHORITY/GATEKEEPER → WORKER → DOC1 → MARIN), security plus VAULT, conflict prevention ("never run 2 conflicting tasks, create a pending list"), DOC1 continuity, a native OS track, and a truthful status report.

User choices: GPT 6 Luna through the Emergent key; email + password owner login; browser built-in speech; VISUAL BOT marked as planned.

## Architecture
FastAPI backend split into core, registry, llm (provider adapters, including Ollama), workers, orchestra and server, with MongoDB and a WebSocket hub. React 19 desktop (window manager and 14 apps). PWA. `native/` holds the mkosi + QEMU kit. `docs/` holds the API, schema, status, roadmap and test results.

## Implemented (2026-11-07)
- JWT login with RBAC roles (orcha, operator, observer), lockout, audit log, step-up re-verification
- 23-component registry with truthful statuses
- MARIN chat: the LLM turns requests into tasks, results are reported back, browser voice
- ORCHESTRA: locks, pending list, dependencies, approvals, cancel, retry, recovery after restart
- Workers: CODY (code generation, syntax checks, sandboxed pytest), DOC1, MEMORY, NYLEZ, BOOTCODER, ENGINE, VAULT delete, CREATE5 agents
- VAULT encryption (AES-256-GCM)
- DOC1 exports (TXT, JSON, ZIP) and session handoffs
- PIGGYBANK budget, Devices, Settings (provider adapter, self-check, source export)

## Backlog
- P1: real isolated sandbox for code execution (container or namespace); WebSocket events scoped by role
- P1: VISUAL BOT image generation; MCP BRIDGE; CREATE5 PROXIES
- P2: vector memory; PostgreSQL/SQLite adapter; native image built and booted in CI

## 2026-11-07 — Source preservation & portability (v1.0.0-build1)
- Release ZIP /app/release/OCTA_HYBRID_OS_BUILD_1.0_FULL.zip (git repo inside, branch main, tag v1.0.0-build1), SHA-256 file + per-file SHA256SUMS; download via Settings (owner only)
- Added: OpenAI-compatible adapter, lazy optional Emergent adapter, migrate.py (schema v2), /api/health, JWT log redaction, Docker Compose w/ healthchecks + nginx proxy, install.sh / install.ps1, selftest.py, seed_sample.py, reset_owner_password.py, mock_openai_compat.py, make_release.py, docs (ARCHITECTURE, HANDOFF, INSTALL_UBUNTU/WINDOWS, GITHUB, openapi.json)
- Not performed: Docker build, Windows, real Ollama, bare-metal Ubuntu, GitHub push (awaiting user authorization)
