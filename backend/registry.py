"""OCTA unified component registry — 23 core components. Status is truthful: operational | partial | experimental | planned."""


def C(num, key, name, resp, caps, perms, status, endpoint, notes):
    return {"num": num, "key": key, "name": name, "responsibility": resp, "capabilities": caps,
            "permissions": perms, "status": status,
            "contract": {"endpoint": endpoint, "transport": "REST/JSON + WebSocket events" if endpoint else "none"},
            "notes": notes}


COMPONENTS = [
    C(1, "MARIN", "MARIN", "AI chat, speech, command interpretation", ["natural-language chat", "intent → structured task", "result reporting", "browser voice I/O"], ["chat.use"], "operational", "/api/marin/chat", "LLM interprets requests into ORCHESTRA tasks. Voice uses the browser Web Speech API (client-side)."),
    C(2, "DOC1", "DOC1", "Documentation, logs, handoffs, export", ["persistent logs", "search", "session handoffs", "TXT/JSON/ZIP export", "AI-written documents"], ["doc1.read", "doc1.write"], "operational", "/api/doc1", "Every entry is labelled by kind (execution, denied, planned, recovery...)."),
    C(3, "CODY", "CODY", "Coding, debugging, testing", ["source generation", "syntax validation (py/js/json/html)", "sandboxed pytest run (best-effort)"], ["code.generate"], "operational", "/api/tasks (code_generate)", "Test execution only runs when generated code passes a static safety policy; otherwise labelled 'not executed'."),
    C(4, "VISUAL_BOT", "VISUAL BOT", "UI design, graphics, image generation", ["image generation"], ["visual.generate"], "planned", None, "Not implemented in Build 1.0. Gatekeeper denies image_generate tasks."),
    C(5, "WAVES", "WAVES", "Audio, speech recognition, synthesis", ["speech-to-text (browser)", "text-to-speech (browser)"], ["chat.use"], "partial", None, "Client-side Web Speech API only; no server audio pipeline. Availability depends on the browser."),
    C(6, "MEMORY", "MEMORY", "Persistent knowledge and retrieval", ["store facts", "keyword retrieval", "context injection into MARIN"], ["memory.rw"], "operational", "/api/memory", "Keyword scoring retrieval — no vector embeddings yet."),
    C(7, "AUTHORITY", "AUTHORITY", "Identity, roles and permissions", ["JWT identity", "role-based permissions", "user management"], ["authority.manage"], "operational", "/api/authority", "Roles: orcha (owner), operator, observer. Enforced server-side."),
    C(8, "GATEKEEPER", "GATEKEEPER", "Security checks and policy enforcement", ["permission checks", "component availability", "budget checks", "URL/SSRF policy", "approval gating", "sandbox policy"], [], "operational", "internal", "Policy is evaluated in code, independent of AI output."),
    C(9, "ENGINE", "ENGINE", "Task and process execution", ["async worker dispatch", "timeouts", "retries", "cancellation", "diagnostic tasks"], ["engine.diagnostic"], "operational", "internal", "Single-process asyncio executor."),
    C(10, "PIGGYBANK", "PIGGYBANK", "Resource and AI usage tracking", ["per-call usage log", "token budget enforcement"], ["piggybank.read"], "operational", "/api/piggybank", "Token counts are estimates (characters ÷ 4), not provider-billed figures."),
    C(11, "ORCHESTRA", "ORCHESTRA", "Scheduling and agent coordination", ["FIFO queue", "resource locks", "conflict → pending list", "dependencies", "approvals", "recovery"], ["task.create"], "operational", "/api/tasks", "NEVER runs two conflicting tasks; conflicting work waits in the pending list."),
    C(12, "VAULT", "VAULT", "Encrypted secrets and protected storage", ["AES-256-GCM encryption", "step-up reveal", "approval-gated deletion"], ["vault.manage", "vault.reveal"], "operational", "/api/vault", "Master key comes from server environment; values never sent to client unless revealed after password re-entry."),
    C(13, "CODY_BOOTCODER", "CODY BOOTCODER", "OS images, bootloaders, installers", ["build-kit generation", "shell syntax validation", "toolchain detection"], ["boot.script"], "partial", "/api/bootcoder", "Generates reproducible scripts. No bootable image is built in this environment (no qemu/mkosi)."),
    C(14, "CREATE5_FACTORY", "CREATE5 FACTORY", "Agent creation and configuration", ["define custom agents", "least-privilege permission set"], ["agent.manage"], "operational", "/api/agents", "Custom agents are LLM personas with a declared permission subset."),
    C(15, "CREATE5_DEPLOYER", "CREATE5 DEPLOYER", "Agent deployment and lifecycle", ["deploy / retire", "run via ORCHESTRA"], ["agent.run"], "partial", "/api/agents/{id}/run", "Agents run in-process through ORCHESTRA; no isolated containers."),
    C(16, "CREATE5_PROXIES", "CREATE5 PROXIES", "Three isolated communication proxies", ["proxy relay"], ["proxy.use"], "planned", None, "Not implemented. Planned as three network-isolated relay processes."),
    C(17, "GATEWAY", "GATEWAY", "APIs, messaging and networking", ["REST API", "WebSocket live events", "OpenAPI docs"], [], "partial", "/api/docs", "No external messaging channels (email/SMS) in Build 1.0."),
    C(18, "DEVICE_MANAGER", "DEVICE MANAGER", "Device discovery and management", ["browser device registration", "trust management"], ["devices.manage"], "partial", "/api/devices", "Registers browser sessions only; no hardware/network discovery."),
    C(19, "OCTAVY_SECURITY", "OCTAVY SECURITY", "Experimental 8×3 trust protocol", ["8 factors × 3 points trust score"], [], "experimental", "/api/security/trust", "Informational prototype; NOT a replacement for established authentication and makes no proven security claims."),
    C(20, "UNIVERSAL_EXECUTOR", "UNIVERSAL EXECUTOR", "Runtime and application adapters", ["python syntax/AST", "node --check", "bash -n", "rlimit sandboxed pytest"], [], "partial", "internal", "Resource-limited subprocesses; not a hardened security boundary."),
    C(21, "NYLEZ_BROWSER", "NYLEZ BROWSER", "Integrated browser and web tools", ["server-side page reader", "SSRF-guarded fetch"], ["web.fetch"], "partial", "/api/tasks (web_fetch)", "Text reader, not a full rendering engine."),
    C(22, "MCP_BRIDGE", "MCP BRIDGE", "External tool and service integration", ["MCP client"], ["mcp.use"], "planned", None, "Not implemented. Contract reserved for Model Context Protocol servers."),
    C(23, "OCTA_DESKTOP", "OCTA DESKTOP", "Unified PRISM graphical environment", ["window manager", "start menu", "taskbar", "PWA install"], [], "operational", "/", "React web desktop; installable as PWA."),
]

BY_KEY = {c["key"]: c for c in COMPONENTS}
