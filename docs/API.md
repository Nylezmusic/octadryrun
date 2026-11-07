# OCTA API (summary)

Interactive OpenAPI docs: `GET /api/docs` · schema: `/api/openapi.json`.
All endpoints except `/api/auth/login` require `Authorization: Bearer <JWT>`. Permission names are enforced server-side (AUTHORITY).

| Method | Path | Permission | Purpose |
|---|---|---|---|
| POST | /api/auth/login | — | `{email,password}` → `{token,user}`; 5 failures / 15 min lockout |
| GET | /api/auth/me | auth | Current user + permissions |
| POST | /api/auth/stepup | auth | Re-verify password (step-up) |
| GET/POST/DELETE | /api/authority/users | authority.manage | User & role management |
| GET | /api/registry | auth | 23 components, statuses, contracts |
| POST | /api/marin/chat | chat.use | `{message, conversation_id?}` → MARIN reply + created task |
| GET | /api/marin/conversations[/{id}/messages] | chat.use | Conversation history |
| GET/POST | /api/tasks | task.view / task.create | List / create task `{type,title,params,depends_on}` |
| POST | /api/tasks/{id}/approve\|reject\|cancel\|retry | task.approve / task.cancel / task.create | Lifecycle actions |
| GET | /api/orchestra/state | task.view | Counts, held locks, worker contracts |
| GET | /api/files/projects, /api/files?project=, /api/files/{id} | files.read | Workspace |
| PUT | /api/files/{id} | files.write | Edit (409 if project locked by a running task) |
| GET | /api/files/projects/{p}/zip | files.read | Download project |
| POST | /api/files/projects/{p}/delete | task.create | Creates approval-gated `file_delete` task |
| GET | /api/doc1/logs?q=&kind= | doc1.read | Searchable continuity log |
| GET | /api/doc1/documents, /api/doc1/handoffs | doc1.read | Documents / handoffs |
| POST | /api/doc1/handoff | doc1.read | Generate session handoff |
| GET | /api/doc1/export?fmt=txt\|json\|zip | doc1.read | Export |
| GET/POST/DELETE | /api/memory | memory.rw | Knowledge base |
| GET/POST | /api/vault | vault.manage | List names / store encrypted secret |
| POST | /api/vault/{name}/reveal | vault.reveal | `{password}` step-up → plaintext |
| POST | /api/vault/{name}/delete | vault.manage | Creates approval-gated `vault_delete` task |
| GET | /api/security/audit | security.read | Audit log |
| GET | /api/security/trust | auth | OCTAVY 8×3 experimental trust score |
| GET | /api/piggybank | piggybank.read | Usage + budget |
| GET/POST/DELETE | /api/devices[...] | auth / devices.manage | Device registry & trust |
| GET/PUT | /api/settings | auth / settings.manage | AI provider adapter & budget |
| GET/POST | /api/agents, /api/agents/{id}/deploy\|retire\|run | agent.manage / agent.run | CREATE5 |
| GET | /api/bootcoder/status\|files\|hardware | auth | Native track |
| POST | /api/system/selfcheck | settings.manage | Built-in integration checks |
| GET | /api/system/export-source | settings.manage | Source ZIP (no .env) |
| WS | /api/ws?token= | auth | Live events: `task`, `message`, `doc1`, `audit` |

## Task types
| type | worker | permission | approval | AI |
|---|---|---|---|---|
| code_generate | CODY | code.generate | — | yes |
| doc_write | DOC1 | doc1.write | — | yes |
| memory_store / memory_recall | MEMORY | memory.rw | — | no |
| web_fetch | NYLEZ BROWSER | web.fetch | — | no |
| boot_script | CODY BOOTCODER | boot.script | — | no |
| file_delete | ENGINE | files.delete | ORCHA | no |
| vault_delete | VAULT | vault.manage | ORCHA | no |
| custom_agent | CREATE5 DEPLOYER | agent.run | — | yes |
| diagnostic_sleep | ENGINE | engine.diagnostic | — | no |
| image_generate / mcp_call / proxy_relay | planned components | — | always denied | — |

## Task status machine
`queued → running → completed | failed (auto-retry once) | cancelled`
`queued ⇄ pending_conflict` (resource locked) · `waiting_dependency` · `blocked` (dependency failed) · `awaiting_approval → queued | rejected` · `denied` (policy).
