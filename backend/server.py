import io
import re
import logging
import os
import json
import shutil
import zipfile
import asyncio
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Optional, List

from fastapi import FastAPI, APIRouter, Depends, HTTPException, Request, WebSocket, WebSocketDisconnect, Query
from fastapi.responses import Response
from starlette.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from cryptography.exceptions import InvalidTag

from core import (db, client, now_iso, new_id, ROLES, has_perm, hash_password, verify_password, create_token, user_from_token,
                  get_current_user, require, public_user, audit, doc1, hub, vault_encrypt, vault_decrypt, client_ip)
from registry import COMPONENTS
from llm import PROVIDERS, get_settings, complete, extract_json, LLMError, usage_total
from workers import WORKERS, search_memories, slug, NATIVE_DIR
from orchestra import orchestra
from migrate import run_migrations

APP_ROOT = Path(__file__).parent.parent
VERSION = (APP_ROOT / "VERSION").read_text().strip() if (APP_ROOT / "VERSION").exists() else "unknown"


class _RedactToken(logging.Filter):
    """Keep JWTs passed as ?token= (WebSocket) out of server logs."""
    def filter(self, record):
        if record.args:
            record.args = tuple(re.sub(r"token=[^&\s\"]+", "token=[REDACTED]", a) if isinstance(a, str) else a for a in record.args)
        return True


for _name in ("uvicorn.access", "uvicorn.error"):
    logging.getLogger(_name).addFilter(_RedactToken())

app = FastAPI(title="OCTA HYBRID OS — OCTAVY PRISM API", version=VERSION, docs_url="/api/docs", openapi_url="/api/openapi.json")
api = APIRouter(prefix="/api")


def strip(docs):
    return [{k: v for k, v in d.items() if k != "_id"} for d in docs]


# ---------- Models ----------
class LoginIn(BaseModel):
    email: str
    password: str


class PasswordIn(BaseModel):
    password: str


class UserIn(BaseModel):
    email: str
    password: str = Field(min_length=8)
    name: str = ""
    role: str


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    conversation_id: Optional[str] = None


class TaskIn(BaseModel):
    type: str
    title: str = ""
    params: dict = {}
    depends_on: List[str] = []


class FileUpdate(BaseModel):
    content: str


class MemoryIn(BaseModel):
    text: str = Field(min_length=1)
    tags: List[str] = []


class SecretIn(BaseModel):
    name: str = Field(min_length=1, max_length=80, pattern=r"^[A-Za-z0-9_.\-]+$")
    value: str = Field(min_length=1)
    note: str = ""


class DeviceIn(BaseModel):
    label: str = ""
    user_agent: str = ""
    platform: str = ""
    screen: str = ""
    fingerprint: str


class TrustIn(BaseModel):
    trusted: bool


class SettingsIn(BaseModel):
    provider: str
    model: str = ""
    ollama_url: str = ""
    ollama_model: str = "llama3.1"
    compat_url: str = ""
    compat_model: str = ""
    token_budget: int = 2000000


class AgentIn(BaseModel):
    name: str = Field(min_length=2, max_length=40)
    purpose: str = ""
    system_prompt: str = Field(min_length=10)
    permissions: List[str] = []


class RunIn(BaseModel):
    instructions: str = Field(min_length=1)


class HardwareIn(BaseModel):
    device: str
    category: str = "other"
    status: str = "untested"
    notes: str = ""


# ---------- Auth / Authority ----------
@api.post("/auth/login")
async def login(body: LoginIn, request: Request):
    email = body.email.lower().strip()
    since = (datetime.now(timezone.utc) - timedelta(minutes=15)).isoformat()
    if await db.login_attempts.count_documents({"email": email, "ts": {"$gte": since}}) >= 5:
        await audit(email, "auth.login", "locked", "Too many failed attempts", "AUTHORITY")
        raise HTTPException(429, "Too many failed attempts. Try again in 15 minutes.")
    user = await db.users.find_one({"email": email}, {"_id": 0})
    if not user or not verify_password(body.password, user["password_hash"]):
        await db.login_attempts.insert_one({"email": email, "ts": now_iso(), "ip": client_ip(request)})
        await audit(email, "auth.login", "denied", "Invalid credentials", "AUTHORITY")
        raise HTTPException(401, "Invalid email or password")
    await db.login_attempts.delete_many({"email": email})
    await db.users.update_one({"id": user["id"]}, {"$set": {"last_login_at": now_iso(), "last_login_ip": client_ip(request)}})
    await audit(email, "auth.login", "allowed", "", "AUTHORITY")
    return {"token": create_token(user), "user": public_user(user)}


@api.get("/auth/me")
async def me(user=Depends(get_current_user)):
    return {**public_user(user), "permissions": ROLES[user["role"]]["perms"]}


@api.post("/auth/stepup")
async def stepup(body: PasswordIn, user=Depends(get_current_user)):
    full = await db.users.find_one({"id": user["id"]})
    if not verify_password(body.password, full["password_hash"]):
        await audit(user["email"], "auth.stepup", "denied", "", "AUTHORITY")
        raise HTTPException(401, "Password incorrect")
    await db.users.update_one({"id": user["id"]}, {"$set": {"last_stepup_at": now_iso()}})
    await audit(user["email"], "auth.stepup", "allowed", "", "AUTHORITY")
    return {"ok": True}


@api.get("/authority/roles")
async def roles(user=Depends(get_current_user)):
    return ROLES


@api.get("/authority/users")
async def list_users(user=Depends(require("authority.manage"))):
    return await db.users.find({}, {"_id": 0, "password_hash": 0}).to_list(200)


@api.post("/authority/users")
async def create_user(body: UserIn, user=Depends(require("authority.manage"))):
    if body.role not in ROLES:
        raise HTTPException(400, "Unknown role")
    email = body.email.lower().strip()
    if await db.users.find_one({"email": email}):
        raise HTTPException(409, "Email already exists")
    doc = {"id": new_id(), "email": email, "name": body.name or email.split("@")[0], "role": body.role,
           "password_hash": hash_password(body.password), "created_at": now_iso()}
    await db.users.insert_one(dict(doc))
    await audit(user["email"], "authority.user.create", "allowed", f"{email} as {body.role}", "AUTHORITY")
    return public_user(doc)


@api.delete("/authority/users/{uid}")
async def delete_user(uid: str, user=Depends(require("authority.manage"))):
    if uid == user["id"]:
        raise HTTPException(400, "ORCHA cannot delete itself")
    await db.users.delete_one({"id": uid})
    await audit(user["email"], "authority.user.delete", "allowed", uid, "AUTHORITY")
    return {"ok": True}


# ---------- Registry ----------
@api.get("/registry")
async def registry(user=Depends(get_current_user)):
    summary = {}
    for c in COMPONENTS:
        summary[c["status"]] = summary.get(c["status"], 0) + 1
    workers = {k: v["component"] for k, v in WORKERS.items()}
    comps = [{**c, "task_types": [t for t, comp in workers.items() if comp == c["key"]]} for c in COMPONENTS]
    return {"components": comps, "summary": summary, "total": len(COMPONENTS)}


# ---------- MARIN ----------
MARIN_SYSTEM = """You are MARIN, the text & voice interface of OCTA HYBRID OS, serving ORCHA (the human owner, final authority).
You translate requests into structured tasks for ORCHESTRA. You NEVER claim that work has been executed: execution happens after
your reply and results are reported separately. Be concise and precise.
Task types you may create (exactly one per reply, or none):
- code_generate (CODY): params {"project": kebab-case slug, "instructions": detailed spec}
- doc_write (DOC1): params {"title", "instructions"}
- memory_store (MEMORY): params {"text"}            — when ORCHA asks you to remember something
- memory_recall (MEMORY): params {"query"}
- web_fetch (NYLEZ BROWSER): params {"url"}          — read a public web page
- boot_script (CODY BOOTCODER): params {"arch": "x86_64"|"aarch64", "hostname"}
- file_delete (ENGINE, sensitive, needs approval): params {"project", "path"(optional)}
- image_generate (VISUAL BOT): NOT IMPLEMENTED in this build — still create it if asked so the Gatekeeper refuses it transparently.
Reply ONLY with JSON: {"reply": "message to ORCHA", "task": null | {"type": "...", "title": "short title", "params": {...}}}"""


@api.get("/marin/conversations")
async def conversations(user=Depends(require("chat.use"))):
    return await db.conversations.find({"owner": user["email"]}, {"_id": 0}).sort("updated_at", -1).to_list(100)


@api.get("/marin/conversations/{cid}/messages")
async def conv_messages(cid: str, user=Depends(require("chat.use"))):
    if not await db.conversations.find_one({"id": cid, "owner": user["email"]}):
        raise HTTPException(404, "Conversation not found")
    return await db.messages.find({"conversation_id": cid}, {"_id": 0}).sort("ts", 1).to_list(1000)


@api.delete("/marin/conversations/{cid}")
async def delete_conv(cid: str, user=Depends(require("chat.use"))):
    await db.conversations.delete_one({"id": cid, "owner": user["email"]})
    await db.messages.delete_many({"conversation_id": cid})
    return {"ok": True}


@api.post("/marin/chat")
async def marin_chat(body: ChatIn, user=Depends(require("chat.use"))):
    cid = body.conversation_id
    if not cid or not await db.conversations.find_one({"id": cid, "owner": user["email"]}):
        cid = new_id()
        await db.conversations.insert_one({"id": cid, "owner": user["email"], "title": body.message[:60], "created_at": now_iso(), "updated_at": now_iso()})
    history = await db.messages.find({"conversation_id": cid}, {"_id": 0}).sort("ts", -1).to_list(12)
    await db.messages.insert_one({"id": new_id(), "conversation_id": cid, "role": "user", "content": body.message, "ts": now_iso()})
    await db.conversations.update_one({"id": cid}, {"$set": {"updated_at": now_iso()}})
    await doc1("conversation", user["email"], body.message[:300], data={"conversation_id": cid})
    mems = await search_memories(body.message, 5)
    prompt = "Conversation so far:\n" + "\n".join(f"{m['role'].upper()}: {m['content'][:800]}" for m in reversed(history))
    if mems:
        prompt += "\n\nRelevant MEMORY entries:\n" + "\n".join(f"- {m['text']}" for m in mems)
    prompt += f"\n\nORCHA: {body.message}"
    try:
        raw = await complete(MARIN_SYSTEM, prompt, user["email"], "marin.interpret")
        try:
            data = extract_json(raw)
        except (ValueError, json.JSONDecodeError):
            data = {"reply": raw, "task": None}
    except LLMError as e:
        msg = f"MARIN could not reach the AI provider: {e}"
        await db.messages.insert_one({"id": new_id(), "conversation_id": cid, "role": "system", "content": msg, "ts": now_iso()})
        return {"conversation_id": cid, "reply": msg, "task": None, "error": True}
    reply = str(data.get("reply") or "")
    await db.messages.insert_one({"id": new_id(), "conversation_id": cid, "role": "marin", "content": reply, "ts": now_iso()})
    task = None
    spec = data.get("task")
    if isinstance(spec, dict) and spec.get("type"):
        task = await orchestra.create(user, spec["type"], spec.get("title", ""), spec.get("params") or {}, cid, origin="marin")
        await db.messages.insert_one({"id": new_id(), "conversation_id": cid, "role": "system", "task_id": task["id"], "ts": now_iso(),
                                      "content": f"ORCHESTRA › task '{task['title']}' → {task['status'].upper()}"
                                      + (f" ({task['steps'][-1]['detail']})" if task["status"] in ("denied", "awaiting_approval") else "")})
    await hub.broadcast({"type": "message", "conversation_id": cid})
    return {"conversation_id": cid, "reply": reply, "task": task}


# ---------- ORCHESTRA / Tasks ----------
@api.get("/tasks")
async def list_tasks(status: Optional[str] = None, type: Optional[str] = None, limit: int = Query(100, le=500), user=Depends(require("task.view"))):
    q = {}
    if status:
        q["status"] = {"$in": status.split(",")}
    if type:
        q["type"] = type
    return await db.tasks.find(q, {"_id": 0}).sort("created_at", -1).to_list(limit)


@api.post("/tasks")
async def create_task(body: TaskIn, user=Depends(require("task.create"))):
    return await orchestra.create(user, body.type, body.title, body.params, depends_on=body.depends_on, origin="api")


@api.get("/tasks/{tid}")
async def get_task(tid: str, user=Depends(require("task.view"))):
    t = await db.tasks.find_one({"id": tid}, {"_id": 0})
    if not t:
        raise HTTPException(404, "Task not found")
    return t


@api.post("/tasks/{tid}/{action}")
async def task_action(tid: str, action: str, user=Depends(get_current_user)):
    perm = {"approve": "task.approve", "reject": "task.approve", "cancel": "task.cancel", "retry": "task.create"}.get(action)
    if not perm:
        raise HTTPException(400, "Unknown action")
    if not has_perm(user, perm):
        await audit(user["email"], f"task.{action}", "denied", f"lacks {perm}", "AUTHORITY")
        raise HTTPException(403, f"AUTHORITY: role '{user['role']}' lacks permission '{perm}'")
    t, err = await orchestra.act(user, tid, action)
    if err:
        raise HTTPException(409 if "Cannot" in err else 404, err)
    return t


@api.get("/orchestra/state")
async def orchestra_state(user=Depends(require("task.view"))):
    counts = {r["_id"]: r["n"] for r in await db.tasks.aggregate([{"$group": {"_id": "$status", "n": {"$sum": 1}}}]).to_list(50)}
    locks = await db.locks.find({}, {"_id": 0}).to_list(200)
    workers = [{"type": k, "component": v["component"], "permission": v["perm"], "sensitive": v["sensitive"], "uses_ai": v["llm"],
                "implemented": v["fn"] is not None} for k, v in WORKERS.items()]
    return {"counts": counts, "locks": locks, "workers": workers, "running": list(orchestra.running.keys())}


# ---------- Files workspace ----------
@api.get("/files/projects")
async def projects(user=Depends(require("files.read"))):
    rows = await db.files.aggregate([{"$group": {"_id": "$project", "count": {"$sum": 1}, "updated_at": {"$max": "$updated_at"}}}, {"$sort": {"updated_at": -1}}]).to_list(200)
    return [{"project": r["_id"], "count": r["count"], "updated_at": r["updated_at"]} for r in rows]


@api.get("/files")
async def list_files(project: str, user=Depends(require("files.read"))):
    return await db.files.find({"project": project}, {"_id": 0, "content": 0}).sort("path", 1).to_list(500)


@api.get("/files/projects/{project}/zip")
async def project_zip(project: str, user=Depends(require("files.read"))):
    files = await db.files.find({"project": project}, {"_id": 0}).to_list(1000)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.writestr(f"{project}/{f['path']}", f["content"])
    return Response(buf.getvalue(), media_type="application/zip", headers={"Content-Disposition": f'attachment; filename="{project}.zip"'})


@api.post("/files/projects/{project}/delete")
async def project_delete(project: str, user=Depends(require("task.create"))):
    return await orchestra.create(user, "file_delete", f"Delete project {project}", {"project": project}, origin="files")


@api.get("/files/{fid}")
async def get_file(fid: str, user=Depends(require("files.read"))):
    f = await db.files.find_one({"id": fid}, {"_id": 0})
    if not f:
        raise HTTPException(404, "File not found")
    return f


@api.put("/files/{fid}")
async def update_file(fid: str, body: FileUpdate, user=Depends(require("files.write"))):
    f = await db.files.find_one({"id": fid}, {"_id": 0})
    if not f:
        raise HTTPException(404, "File not found")
    lock = await db.locks.find_one({"resource": f"project:{f['project']}"})
    if lock:
        raise HTTPException(409, f"ORCHESTRA: project locked by running task '{lock['title']}'")
    await db.files.update_one({"id": fid}, {"$set": {"content": body.content, "version": f["version"] + 1, "updated_at": now_iso()}})
    await doc1("execution", user["email"], f"Manual edit {f['project']}/{f['path']} → v{f['version'] + 1}")
    return {"ok": True, "version": f["version"] + 1}


# ---------- DOC1 ----------
@api.get("/doc1/logs")
async def doc1_logs(q: str = "", kind: str = "", limit: int = Query(200, le=1000), user=Depends(require("doc1.read"))):
    query = {}
    if kind:
        query["kind"] = {"$in": kind.split(",")}
    if q:
        query["$or"] = [{"message": {"$regex": re.escape(q), "$options": "i"}}, {"actor": {"$regex": re.escape(q), "$options": "i"}}]
    return await db.doc1_logs.find(query, {"_id": 0}).sort("ts", -1).to_list(limit)


@api.get("/doc1/documents")
async def documents(q: str = "", user=Depends(require("doc1.read"))):
    query = {"$or": [{"title": {"$regex": re.escape(q), "$options": "i"}}, {"content": {"$regex": re.escape(q), "$options": "i"}}]} if q else {}
    return await db.documents.find(query, {"_id": 0}).sort("created_at", -1).to_list(200)


@api.post("/doc1/handoff")
async def make_handoff(user=Depends(require("doc1.read"))):
    tasks = await db.tasks.find({}, {"_id": 0, "steps": 0, "result": 0}).sort("created_at", -1).to_list(30)
    counts = {}
    for t in await db.tasks.find({}, {"_id": 0, "status": 1}).to_list(5000):
        counts[t["status"]] = counts.get(t["status"], 0) + 1
    decisions = await db.doc1_logs.find({"kind": "decision"}, {"_id": 0}).sort("ts", -1).to_list(15)
    lines = [f"# OCTA Session Handoff — {now_iso()}", f"Prepared by DOC1 for {user['email']}", "", "## Task status totals"]
    lines += [f"- {k}: {v}" for k, v in sorted(counts.items())] or ["- none"]
    lines += ["", "## Open items (need attention)"]
    lines += [f"- [{t['status']}] {t['title']} ({t['type']}) id={t['id']}" for t in tasks if t["status"] in ("awaiting_approval", "pending_conflict", "waiting_dependency", "queued", "running", "failed", "blocked")] or ["- none"]
    lines += ["", "## Recent tasks"] + [f"- {t['created_at'][:19]} [{t['status']}] {t['title']}" for t in tasks]
    lines += ["", "## Recent ORCHA decisions"] + ([f"- {d['ts'][:19]} {d['actor']}: {d['message']}" for d in decisions] or ["- none"])
    doc = {"id": new_id(), "created_at": now_iso(), "author": user["email"], "content": "\n".join(lines)}
    await db.handoffs.insert_one(dict(doc))
    await doc1("handoff", "DOC1", "Session handoff generated", data={"handoff_id": doc["id"]})
    return doc


@api.get("/doc1/handoffs")
async def handoffs(user=Depends(require("doc1.read"))):
    return await db.handoffs.find({}, {"_id": 0}).sort("created_at", -1).to_list(50)


@api.get("/doc1/export")
async def doc1_export(fmt: str = "json", user=Depends(require("doc1.read"))):
    logs = await db.doc1_logs.find({}, {"_id": 0}).sort("ts", 1).to_list(20000)
    txt = "\n".join(f"{l['ts']} [{l['kind'].upper()}] {l['actor']}: {l['message']}" for l in logs)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    await audit(user["email"], f"doc1.export:{fmt}", "allowed", "", "DOC1")
    if fmt == "txt":
        return Response(txt, media_type="text/plain", headers={"Content-Disposition": f'attachment; filename="doc1-{stamp}.txt"'})
    if fmt == "json":
        return Response(json.dumps(logs, indent=2), media_type="application/json", headers={"Content-Disposition": f'attachment; filename="doc1-{stamp}.json"'})
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("doc1_logs.json", json.dumps(logs, indent=2))
        z.writestr("doc1_logs.txt", txt)
        z.writestr("tasks.json", json.dumps(await db.tasks.find({}, {"_id": 0}).to_list(5000), indent=2))
        z.writestr("handoffs.json", json.dumps(await db.handoffs.find({}, {"_id": 0}).to_list(500), indent=2))
        for d in await db.documents.find({}, {"_id": 0}).to_list(1000):
            z.writestr(f"documents/{slug(d['title'])}-{d['id'][:6]}.md", d["content"])
        for f in await db.files.find({}, {"_id": 0}).to_list(5000):
            z.writestr(f"workspace/{f['project']}/{f['path']}", f["content"])
    return Response(buf.getvalue(), media_type="application/zip", headers={"Content-Disposition": f'attachment; filename="doc1-{stamp}.zip"'})


# ---------- MEMORY ----------
@api.get("/memory")
async def memory_list(q: str = "", user=Depends(require("memory.rw"))):
    if q:
        return await search_memories(q, 50)
    return await db.memories.find({}, {"_id": 0}).sort("created_at", -1).to_list(500)


@api.post("/memory")
async def memory_add(body: MemoryIn, user=Depends(require("memory.rw"))):
    doc = {"id": new_id(), "text": body.text, "tags": body.tags, "source": f"manual:{user['email']}", "created_at": now_iso()}
    await db.memories.insert_one(dict(doc))
    await doc1("execution", "MEMORY", f"Memory stored: {body.text[:100]}")
    return doc


@api.delete("/memory/{mid}")
async def memory_delete(mid: str, user=Depends(require("memory.rw"))):
    await db.memories.delete_one({"id": mid})
    return {"ok": True}


# ---------- VAULT ----------
@api.get("/vault")
async def vault_list(user=Depends(require("vault.manage"))):
    return await db.vault.find({}, {"_id": 0, "ciphertext": 0}).sort("name", 1).to_list(500)


@api.post("/vault")
async def vault_add(body: SecretIn, user=Depends(require("vault.manage"))):
    if await db.vault.find_one({"name": body.name}):
        raise HTTPException(409, "A secret with this name exists")
    await db.vault.insert_one({"id": new_id(), "name": body.name, "note": body.note, "ciphertext": vault_encrypt(body.name, body.value),
                               "algorithm": "AES-256-GCM", "created_by": user["email"], "created_at": now_iso(), "last_revealed_at": None})
    await audit(user["email"], "vault.store", "allowed", body.name, "VAULT")
    return {"ok": True, "name": body.name}


@api.post("/vault/{name}/reveal")
async def vault_reveal(name: str, body: PasswordIn, user=Depends(require("vault.reveal"))):
    full = await db.users.find_one({"id": user["id"]})
    if not verify_password(body.password, full["password_hash"]):
        await audit(user["email"], "vault.reveal", "denied", f"{name}: step-up failed", "VAULT")
        raise HTTPException(401, "Step-up verification failed")
    s = await db.vault.find_one({"name": name})
    if not s:
        raise HTTPException(404, "Secret not found")
    try:
        value = vault_decrypt(name, s["ciphertext"])
    except InvalidTag:
        await audit(user["email"], "vault.reveal", "error", f"{name}: integrity check failed", "VAULT")
        raise HTTPException(500, "Integrity check failed — ciphertext tampered or key changed")
    await db.vault.update_one({"name": name}, {"$set": {"last_revealed_at": now_iso()}})
    await db.users.update_one({"id": user["id"]}, {"$set": {"last_stepup_at": now_iso()}})
    await audit(user["email"], "vault.reveal", "allowed", name, "VAULT")
    return {"name": name, "value": value}


@api.post("/vault/{name}/delete")
async def vault_delete_req(name: str, user=Depends(require("vault.manage"))):
    return await orchestra.create(user, "vault_delete", f"Delete secret {name}", {"name": name}, origin="vault")


# ---------- Security ----------
@api.get("/security/audit")
async def audit_log(result: str = "", limit: int = Query(200, le=1000), user=Depends(require("security.read"))):
    q = {"result": result} if result else {}
    return await db.audit.find(q, {"_id": 0}).sort("ts", -1).to_list(limit)


def _age_minutes(iso):
    return (datetime.now(timezone.utc) - datetime.fromisoformat(iso)).total_seconds() / 60 if iso else None


@api.get("/security/trust")
async def trust(user=Depends(get_current_user)):
    full = await db.users.find_one({"id": user["id"]}, {"_id": 0})
    session_age = (datetime.now(timezone.utc).timestamp() - user["_iat"]) / 60
    device = await db.devices.find_one({"id": user["_device"]}, {"_id": 0}) if user["_device"] else None
    day = (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat()
    hour = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    fails = await db.audit.count_documents({"actor": user["email"], "action": "auth.login", "result": "denied", "ts": {"$gte": day}})
    denials = await db.audit.count_documents({"actor": user["email"], "result": "denied", "action": {"$ne": "auth.login"}, "ts": {"$gte": hour}})
    su = _age_minutes(full.get("last_stepup_at"))

    def tier(v, cuts):
        return next((3 - i for i, c in enumerate(cuts) if v <= c), 0)
    factors = [
        ("Credential", "Password verified for this session (JWT signature valid)", 3),
        ("Session freshness", f"Session age {session_age:.0f} min", tier(session_age, [60, 360, 720])),
        ("Known device", "Device registered in DEVICE MANAGER" if device else "Unregistered device", 3 if device else 0),
        ("Trusted device", "ORCHA marked this device trusted" if device and device.get("trusted") else "Device not trusted", 3 if device and device.get("trusted") else 0),
        ("Login history", f"{fails} failed logins in 24h", tier(fails, [0, 2, 4])),
        ("Network consistency", "Same IP as login" if user["_ip"] == full.get("last_login_ip") else "IP differs from login", 3 if user["_ip"] == full.get("last_login_ip") else 1),
        ("Step-up recency", f"Last step-up {su:.0f} min ago" if su is not None else "No step-up yet", tier(su, [15, 1440, 10 ** 9]) if su is not None else 0),
        ("Behaviour", f"{denials} denied actions in last hour", tier(denials, [0, 2, 5])),
    ]
    score = sum(f[2] for f in factors)
    level = "HIGH" if score >= 20 else "MEDIUM" if score >= 14 else "LOW"
    return {"protocol": "OCTAVY 8×3 (experimental)", "score": score, "max": 24, "level": level,
            "factors": [{"name": n, "detail": d, "points": p} for n, d, p in factors],
            "disclaimer": "Experimental informational trust model. Access control is enforced by AUTHORITY (JWT + RBAC) and GATEKEEPER, not by this score."}


# ---------- PIGGYBANK ----------
@api.get("/piggybank")
async def piggybank(user=Depends(require("piggybank.read"))):
    by_model = await db.usage.aggregate([{"$group": {"_id": {"m": "$model", "p": "$provider"}, "calls": {"$sum": 1}, "tokens": {"$sum": "$total_tokens"}}}]).to_list(50)
    by_purpose = await db.usage.aggregate([{"$group": {"_id": "$purpose", "calls": {"$sum": 1}, "tokens": {"$sum": "$total_tokens"}}}, {"$sort": {"tokens": -1}}]).to_list(50)
    s = await get_settings()
    return {"total_tokens": await usage_total(), "budget": s["token_budget"], "calls": await db.usage.count_documents({}),
            "by_model": [{"model": r["_id"]["m"], "provider": r["_id"]["p"], "calls": r["calls"], "tokens": r["tokens"]} for r in by_model],
            "by_purpose": [{"purpose": r["_id"], "calls": r["calls"], "tokens": r["tokens"]} for r in by_purpose],
            "recent": await db.usage.find({}, {"_id": 0}).sort("ts", -1).to_list(30), "note": "Token counts are estimates (chars ÷ 4)."}


# ---------- Devices ----------
@api.get("/devices")
async def devices(user=Depends(get_current_user)):
    return await db.devices.find({"owner": user["email"]}, {"_id": 0}).sort("last_seen", -1).to_list(100)


@api.post("/devices/register")
async def device_register(body: DeviceIn, request: Request, user=Depends(get_current_user)):
    ex = await db.devices.find_one({"owner": user["email"], "fingerprint": body.fingerprint}, {"_id": 0})
    upd = {"user_agent": body.user_agent[:300], "platform": body.platform, "screen": body.screen, "last_seen": now_iso(), "ip": client_ip(request)}
    if ex:
        await db.devices.update_one({"id": ex["id"]}, {"$set": upd})
        return {**ex, **upd}
    doc = {"id": new_id(), "owner": user["email"], "fingerprint": body.fingerprint, "label": body.label or body.platform or "Browser",
           "trusted": False, "first_seen": now_iso(), "kind": "browser-session", **upd}
    await db.devices.insert_one(dict(doc))
    await audit(user["email"], "device.register", "allowed", doc["label"], "DEVICE_MANAGER")
    return doc


@api.post("/devices/{did}/trust")
async def device_trust(did: str, body: TrustIn, user=Depends(require("devices.manage"))):
    await db.devices.update_one({"id": did, "owner": user["email"]}, {"$set": {"trusted": body.trusted}})
    await audit(user["email"], "device.trust", "allowed", f"{did} → {body.trusted}", "DEVICE_MANAGER")
    return {"ok": True}


@api.delete("/devices/{did}")
async def device_delete(did: str, user=Depends(require("devices.manage"))):
    await db.devices.delete_one({"id": did, "owner": user["email"]})
    return {"ok": True}


# ---------- Settings ----------
@api.get("/settings")
async def settings_get(user=Depends(get_current_user)):
    return {"settings": await get_settings(), "providers": PROVIDERS}


@api.put("/settings")
async def settings_put(body: SettingsIn, user=Depends(require("settings.manage"))):
    if body.provider not in PROVIDERS:
        raise HTTPException(400, "Unknown provider")
    if body.provider not in ("ollama", "openai-compatible") and body.model not in PROVIDERS[body.provider]["models"]:
        raise HTTPException(400, "Model not available for provider")
    await db.settings.update_one({"id": "system"}, {"$set": body.model_dump()}, upsert=True)
    await audit(user["email"], "settings.update", "allowed", f"{body.provider}/{body.model or body.ollama_model}", "OCTA_DESKTOP")
    await doc1("decision", user["email"], f"AI provider set to {body.provider} ({body.model or body.ollama_model})")
    return await get_settings()


# ---------- CREATE5 ----------
@api.get("/agents")
async def agents(user=Depends(get_current_user)):
    return await db.agents.find({}, {"_id": 0}).sort("created_at", -1).to_list(200)


@api.post("/agents")
async def agent_create(body: AgentIn, user=Depends(require("agent.manage"))):
    perms = [p for p in body.permissions if p in ROLES["operator"]["perms"]]
    doc = {"id": new_id(), "name": body.name.upper(), "purpose": body.purpose, "system_prompt": body.system_prompt,
           "permissions": perms, "status": "configured", "created_by": user["email"], "created_at": now_iso(), "runs": 0}
    await db.agents.insert_one(dict(doc))
    await doc1("build", "CREATE5_FACTORY", f"Agent {doc['name']} configured")
    return doc


@api.post("/agents/{aid}/{action}")
async def agent_action(aid: str, action: str, body: Optional[RunIn] = None, user=Depends(get_current_user)):
    a = await db.agents.find_one({"id": aid}, {"_id": 0})
    if not a:
        raise HTTPException(404, "Agent not found")
    if action in ("deploy", "retire"):
        if not has_perm(user, "agent.manage"):
            raise HTTPException(403, "AUTHORITY: lacks 'agent.manage'")
        status = "deployed" if action == "deploy" else "retired"
        await db.agents.update_one({"id": aid}, {"$set": {"status": status}})
        await doc1("decision", user["email"], f"CREATE5 DEPLOYER: agent {a['name']} → {status}")
        return {**a, "status": status}
    if action == "run":
        if not body:
            raise HTTPException(400, "instructions required")
        await db.agents.update_one({"id": aid}, {"$inc": {"runs": 1}})
        return await orchestra.create(user, "custom_agent", f"{a['name']}: {body.instructions[:60]}", {"agent_id": aid, "instructions": body.instructions}, origin="create5")
    raise HTTPException(400, "Unknown action")


# ---------- BOOTCODER ----------
@api.get("/bootcoder/status")
async def boot_status(user=Depends(get_current_user)):
    tools = {t: bool(shutil.which(t)) for t in ["qemu-system-x86_64", "qemu-img", "mkosi", "debootstrap", "xorriso", "mksquashfs", "grub-mkrescue", "bash", "node"]}
    return {"tools": tools, "can_build_image": tools["mkosi"] or tools["debootstrap"], "can_boot_vm": tools["qemu-system-x86_64"],
            "verdict": "Image build and VM boot are NOT possible in this environment; scripts are generated and syntax-checked only."
            if not tools["qemu-system-x86_64"] else "qemu available — VM testing possible."}


@api.get("/bootcoder/files")
async def boot_files(user=Depends(get_current_user)):
    return [{"path": str(f.relative_to(NATIVE_DIR)), "content": f.read_text()} for f in sorted(NATIVE_DIR.rglob("*")) if f.is_file()]


@api.get("/bootcoder/hardware")
async def hw_list(user=Depends(get_current_user)):
    return await db.hardware.find({}, {"_id": 0}).sort("created_at", -1).to_list(500)


@api.post("/bootcoder/hardware")
async def hw_add(body: HardwareIn, user=Depends(require("boot.script"))):
    doc = {"id": new_id(), **body.model_dump(), "created_at": now_iso()}
    await db.hardware.insert_one(dict(doc))
    return doc


# ---------- System ----------
@api.get("/system/status")
async def sys_status(user=Depends(get_current_user)):
    s = await get_settings()
    model = {"ollama": s["ollama_model"], "openai-compatible": s.get("compat_model")}.get(s["provider"], s["model"])
    return {"version": app.version, "provider": s["provider"], "model": model,
            "running": len(orchestra.running), "locks": len(orchestra.held), "ws_clients": len(hub.sockets),
            "tasks": await db.tasks.count_documents({}), "time": now_iso()}


@api.post("/system/selfcheck")
async def selfcheck(user=Depends(require("settings.manage"))):
    results = []

    async def check(name, fn):
        try:
            ok, detail = await fn()
        except Exception as e:
            ok, detail = False, str(e)
        results.append({"check": name, "passed": ok, "detail": detail})

    async def ping():
        await db.command("ping")
        return True, "MongoDB reachable"

    async def crypto():
        blob = vault_encrypt("selfcheck", "secret-value")
        ok = vault_decrypt("selfcheck", blob) == "secret-value"
        try:
            vault_decrypt("other-name", blob)
            return False, "AAD binding not enforced"
        except InvalidTag:
            return ok, "AES-256-GCM round-trip OK; tampered context rejected"

    async def bcrypt_check():
        h = hash_password("probe-pass")
        return verify_password("probe-pass", h) and not verify_password("wrong", h), "bcrypt hash/verify OK"

    async def perms():
        ok = not has_perm({"role": "observer"}, "code.generate") and has_perm({"role": "orcha"}, "vault.reveal") and not has_perm({"role": "operator"}, "vault.reveal")
        return ok, "Least-privilege matrix enforced (observer≠code, operator≠vault)"

    async def reg():
        return len(COMPONENTS) == 23, f"{len(COMPONENTS)} components registered"

    async def gate():
        ok1, c1 = await orchestra.gatekeeper({"role": "observer"}, "code_generate", {})
        ok2, c2 = await orchestra.gatekeeper(user, "image_generate", {})
        ok3, c3 = await orchestra.gatekeeper(user, "web_fetch", {"url": "http://127.0.0.1/"})
        return not ok1 and not ok2 and not ok3, "Gatekeeper denies: unauthorised role, planned component, SSRF target"

    for n, f in [("database", ping), ("vault_crypto", crypto), ("password_hashing", bcrypt_check), ("permissions", perms), ("registry", reg), ("gatekeeper", gate)]:
        await check(n, f)
    await doc1("execution", "OCTA", f"Self-check: {sum(r['passed'] for r in results)}/{len(results)} passed")
    return {"results": results, "passed": all(r["passed"] for r in results), "ts": now_iso()}


@api.get("/system/export-source")
async def export_source(user=Depends(require("settings.manage"))):
    buf = io.BytesIO()
    skip = {"node_modules", "__pycache__", ".git", "build", ".cache"}
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for sub in ["backend", "frontend/src", "frontend/public", "native", "docs"]:
            for f in (APP_ROOT / sub).rglob("*"):
                if f.is_file() and not skip & set(f.parts) and f.name != ".env":
                    z.write(f, f"octa-hybrid-os/{f.relative_to(APP_ROOT)}")
        for name in ["README.md", "docker-compose.yml", "frontend/package.json", "frontend/tailwind.config.js", "frontend/craco.config.js"]:
            if (APP_ROOT / name).exists():
                z.write(APP_ROOT / name, f"octa-hybrid-os/{name}")
        z.writestr("octa-hybrid-os/backend/.env.example", "MONGO_URL=\nDB_NAME=\nCORS_ORIGINS=\nJWT_SECRET=\nVAULT_MASTER_KEY=\nADMIN_EMAIL=\nADMIN_PASSWORD=\nEMERGENT_LLM_KEY=\n")
    await audit(user["email"], "system.export_source", "allowed", "", "DOC1")
    return Response(buf.getvalue(), media_type="application/zip", headers={"Content-Disposition": 'attachment; filename="octa-hybrid-os-source.zip"'})


@api.get("/health")
async def health():
    try:
        await db.command("ping")
        db_ok = True
    except Exception:
        db_ok = False
    sched = bool(orchestra.loop_task and not orchestra.loop_task.done())
    ver = await db.schema_version.find_one({"id": "schema"}, {"_id": 0})
    body = {"status": "ok" if db_ok and sched else "degraded", "database": db_ok, "scheduler": sched,
            "schema_version": ver["version"] if ver else None, "build": app.version, "time": now_iso()}
    return Response(json.dumps(body), status_code=200 if body["status"] == "ok" else 503, media_type="application/json")


RELEASE_DIR = APP_ROOT / "release"


@api.get("/system/release/info")
async def release_info(user=Depends(require("settings.manage"))):
    f = RELEASE_DIR / "RELEASE_INFO.json"
    if not f.exists():
        raise HTTPException(404, "No release package has been built yet")
    return json.loads(f.read_text())


@api.get("/system/release/download")
async def release_download(user=Depends(require("settings.manage"))):
    info = json.loads((RELEASE_DIR / "RELEASE_INFO.json").read_text()) if (RELEASE_DIR / "RELEASE_INFO.json").exists() else None
    if not info or not (RELEASE_DIR / info["archive"]).exists():
        raise HTTPException(404, "No release package has been built yet")
    await audit(user["email"], "system.release_download", "allowed", info["archive"], "DOC1")
    return Response((RELEASE_DIR / info["archive"]).read_bytes(), media_type="application/zip",
                    headers={"Content-Disposition": f'attachment; filename="{info["archive"]}"', "X-SHA256": info["sha256"]})


@api.get("/")
async def root():
    return {"system": "OCTA HYBRID OS", "build": app.version}


@api.websocket("/ws")
async def ws_endpoint(ws: WebSocket, token: str = ""):
    try:
        await user_from_token(token)
    except HTTPException:
        await ws.close(code=4401)
        return
    await ws.accept()
    hub.sockets.add(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        hub.sockets.discard(ws)


app.include_router(api)
app.add_middleware(CORSMiddleware, allow_credentials=False, allow_origins=os.environ["CORS_ORIGINS"].split(","), allow_methods=["*"], allow_headers=["*"])


@app.on_event("startup")
async def startup():
    await run_migrations(db)
    await orchestra.start()


@app.on_event("shutdown")
async def shutdown():
    if orchestra.loop_task:
        orchestra.loop_task.cancel()
    client.close()
