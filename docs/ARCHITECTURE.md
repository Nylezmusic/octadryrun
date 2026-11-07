# OCTA Architecture

## Command hierarchy and execution pipeline
```mermaid
flowchart LR
  ORCHA([ORCHA · human owner]) -->|chat / voice| MARIN
  MARIN -->|structured task| ORCHESTRA
  ORCHESTRA --> AUTH[AUTHORITY · RBAC]
  AUTH --> GATE[GATEKEEPER · policy]
  GATE -->|sensitive| APPROVAL{{ORCHA approval}}
  APPROVAL --> QUEUE
  GATE -->|allowed| QUEUE[(Queue + locks)]
  QUEUE -->|lock free| ENGINE
  QUEUE -->|lock held| PENDING[(Pending list)]
  PENDING --> QUEUE
  ENGINE --> W[Workers: CODY · DOC1 · MEMORY · NYLEZ · BOOTCODER · CREATE5 · VAULT]
  W --> UE[UNIVERSAL EXECUTOR · validation]
  UE --> DOC1[(DOC1 logs)]
  DOC1 --> MARIN
  MARIN --> ORCHA
```

## Deployment topology (Docker Compose)
```mermaid
flowchart LR
  Browser -->|:8080| NGINX[frontend · nginx + React build]
  NGINX -->|/api, /api/ws| API[backend · FastAPI :8001]
  API --> MONGO[(MongoDB 7)]
  API -->|OpenAI-compatible HTTP| LLM[Ollama / LM Studio / vLLM / OpenAI]
```

## Code map
| Layer | Files | Responsibility |
|---|---|---|
| Identity & security | `backend/core.py` | JWT, roles, `require(perm)`, audit, AES-GCM, WebSocket hub |
| Registry | `backend/registry.py` | 23 component definitions |
| Providers | `backend/llm.py` | Adapter interface `complete(system, prompt, actor, purpose)` |
| Workers | `backend/workers.py` | `WORKERS` map: type → component, permission, sensitivity, lock function, implementation |
| Coordination | `backend/orchestra.py` | `create` (gatekeeper), `tick` (locks/deps), `_run`, `act` (approve/reject/cancel/retry), `recover` |
| API | `backend/server.py` | REST + WebSocket |
| Migrations | `backend/migrate.py` | Indexes, schema version, owner seed |
| Desktop | `frontend/src/components/os` | Window manager, taskbar, start menu, live channel |
| Apps | `frontend/src/components/apps` | One file per desktop app |
| Native | `native/` | mkosi image, QEMU/OVMF test, recovery plan |

## Concurrency rule
Each task declares its resources (for example `project:<slug>`). The scheduler runs once per second, in FIFO order:
1. If a dependency failed, was cancelled or doesn't exist, the task is marked **blocked**. If a dependency hasn't finished yet, the task is marked **waiting_dependency** and reserves its resources.
2. If any resource is held by a running task, or reserved by an earlier waiting task, the task goes to **pending_conflict**.
3. Otherwise the scheduler acquires every lock and dispatches the task. Locks are released in `finally`.

This guarantees that two conflicting tasks never run at the same time.
