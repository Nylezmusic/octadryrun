import os
import uuid
import base64
import logging
from datetime import datetime, timezone, timedelta
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).parent
load_dotenv(ROOT / ".env")

import bcrypt  # noqa: E402
import jwt  # noqa: E402
from fastapi import Request, HTTPException, Depends  # noqa: E402
from motor.motor_asyncio import AsyncIOMotorClient  # noqa: E402
from cryptography.hazmat.primitives.ciphers.aead import AESGCM  # noqa: E402

log = logging.getLogger("octa")
client = AsyncIOMotorClient(os.environ["MONGO_URL"])
db = client[os.environ["DB_NAME"]]
JWT_SECRET = os.environ["JWT_SECRET"]
_VAULT_KEY = bytes.fromhex(os.environ["VAULT_MASTER_KEY"])


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def new_id():
    return str(uuid.uuid4())


ROLES = {
    "orcha": {"label": "ORCHA — Owner", "perms": ["*"]},
    "operator": {"label": "Operator", "perms": [
        "chat.use", "task.create", "task.view", "task.cancel", "code.generate", "doc1.read", "doc1.write",
        "memory.rw", "files.read", "files.write", "web.fetch", "registry.read", "agent.run", "engine.diagnostic"]},
    "observer": {"label": "Observer", "perms": ["task.view", "doc1.read", "files.read", "registry.read"]},
}


def has_perm(user, perm):
    perms = ROLES.get(user.get("role"), {}).get("perms", [])
    return "*" in perms or perm in perms


def hash_password(p):
    return bcrypt.hashpw(p.encode(), bcrypt.gensalt()).decode()


def verify_password(p, h):
    try:
        return bcrypt.checkpw(p.encode(), h.encode())
    except ValueError:
        return False


def create_token(user, minutes=720):
    t = datetime.now(timezone.utc)
    payload = {"sub": user["id"], "role": user["role"], "type": "access", "iat": t, "exp": t + timedelta(minutes=minutes)}
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


def decode_token(token):
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(401, "Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Invalid token")
    if payload.get("type") != "access":
        raise HTTPException(401, "Invalid token type")
    return payload


async def user_from_token(token):
    payload = decode_token(token)
    user = await db.users.find_one({"id": payload["sub"]}, {"_id": 0, "password_hash": 0})
    if not user:
        raise HTTPException(401, "User not found")
    user["_iat"] = payload["iat"]
    return user


def client_ip(request: Request):
    fwd = request.headers.get("x-forwarded-for", "")
    return fwd.split(",")[0].strip() if fwd else (request.client.host if request.client else "")


async def get_current_user(request: Request):
    h = request.headers.get("Authorization", "")
    if not h.startswith("Bearer "):
        raise HTTPException(401, "Not authenticated")
    user = await user_from_token(h[7:])
    user["_ip"] = client_ip(request)
    user["_device"] = request.headers.get("x-octa-device", "")
    return user


def require(perm):
    async def dep(user=Depends(get_current_user)):
        if not has_perm(user, perm):
            await audit(user["email"], f"permission:{perm}", "denied", f"role '{user['role']}' lacks '{perm}'", "AUTHORITY")
            raise HTTPException(403, f"AUTHORITY: role '{user['role']}' lacks permission '{perm}'")
        return user
    return dep


def public_user(u):
    return {k: v for k, v in u.items() if not k.startswith("_") and k != "password_hash"}


class Hub:
    def __init__(self):
        self.sockets = set()

    async def broadcast(self, event):
        for ws in list(self.sockets):
            try:
                await ws.send_json(event)
            except Exception:
                self.sockets.discard(ws)


hub = Hub()


async def audit(actor, action, result, detail="", component="GATEKEEPER"):
    await db.audit.insert_one({"id": new_id(), "ts": now_iso(), "actor": actor, "action": action,
                               "result": result, "detail": detail, "component": component})
    await hub.broadcast({"type": "audit"})


async def doc1(kind, actor, message, task_id=None, data=None):
    """kind: execution | denied | planned | decision | conversation | recovery | build | handoff | system"""
    await db.doc1_logs.insert_one({"id": new_id(), "ts": now_iso(), "kind": kind, "actor": actor,
                                   "message": message, "task_id": task_id, "data": data or {}})
    await hub.broadcast({"type": "doc1"})


def vault_encrypt(name, value):
    nonce = os.urandom(12)
    ct = AESGCM(_VAULT_KEY).encrypt(nonce, value.encode(), name.encode())
    return base64.b64encode(nonce + ct).decode()


def vault_decrypt(name, blob):
    raw = base64.b64decode(blob)
    return AESGCM(_VAULT_KEY).decrypt(raw[:12], raw[12:], name.encode()).decode()
