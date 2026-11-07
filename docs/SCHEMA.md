# OCTA Database Schema (MongoDB)

All documents use a string UUID `id`; Mongo `_id` is never exposed. Timestamps are ISO-8601 UTC strings.

| Collection | Fields | Indexes |
|---|---|---|
| users | id, email, name, role(orcha/operator/observer), password_hash(bcrypt), created_at, last_login_at, last_login_ip, last_stepup_at | email unique, id unique |
| login_attempts | email, ts, ip | email |
| tasks | id, type, title, params{}, worker, resources[], depends_on[], status, sensitive, created_by, conversation_id, retries, max_retries, steps[{stage,status,detail,ts}], result{}, error, conflict_with[], created_at, started_at, finished_at | id unique, (status, created_at) |
| locks | resource, task_id, title, acquired_at (mirror of in-memory lock table, cleared on boot) | — |
| conversations | id, owner, title, created_at, updated_at | — |
| messages | id, conversation_id, role(user/marin/system), content, task_id?, ts | (conversation_id, ts) |
| doc1_logs | id, ts, kind(execution/planned/denied/decision/conversation/recovery/handoff/build/system), actor, message, task_id, data{} | ts desc |
| documents | id, title, content(markdown), task_id, author, created_at | — |
| handoffs | id, author, content, created_at | — |
| files | id, project, path, content, version, task_id, created_at, updated_at | (project, path) unique |
| memories | id, text, tags[], source, created_at | — |
| vault | id, name, note, ciphertext(base64 nonce‖AES-GCM ct), algorithm, created_by, created_at, last_revealed_at | name unique |
| audit | id, ts, actor, action, result(allowed/denied/locked/error), detail, component | ts desc |
| usage | id, ts, actor, purpose, provider, model, input_tokens, output_tokens, total_tokens, estimated | — |
| devices | id, owner, fingerprint, label, kind, trusted, user_agent, platform, screen, ip, first_seen, last_seen | — |
| agents | id, name, purpose, system_prompt, permissions[], status(configured/deployed/retired), runs, created_by, created_at | — |
| hardware | id, device, category, status, notes, created_at | — |
| settings | id="system", provider, model, ollama_url, ollama_model, token_budget | — |

A PostgreSQL/SQLite port is planned; the access layer is concentrated in `server.py`, `orchestra.py` and `workers.py`.
