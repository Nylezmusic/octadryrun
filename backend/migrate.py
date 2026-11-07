"""OCTA database migrations (MongoDB). Idempotent; run automatically on startup or manually: `python migrate.py`."""
import os
import asyncio
from core import now_iso, new_id, hash_password

SCHEMA_VERSION = 2


async def m1_indexes(db):
    await db.users.create_index("email", unique=True)
    await db.users.create_index("id", unique=True)
    await db.tasks.create_index("id", unique=True)
    await db.tasks.create_index([("status", 1), ("created_at", 1)])
    await db.vault.create_index("name", unique=True)
    await db.files.create_index([("project", 1), ("path", 1)], unique=True)
    await db.messages.create_index([("conversation_id", 1), ("ts", 1)])
    await db.doc1_logs.create_index([("ts", -1)])
    await db.audit.create_index([("ts", -1)])
    await db.login_attempts.create_index("email")


async def m2_task_defaults(db):
    await db.tasks.update_many({"max_retries": {"$exists": False}}, {"$set": {"max_retries": 1}})
    await db.tasks.update_many({"conflict_with": {"$exists": False}}, {"$set": {"conflict_with": []}})


MIGRATIONS = [(1, m1_indexes), (2, m2_task_defaults)]


async def seed_owner(db):
    email, pw = os.environ["ADMIN_EMAIL"].lower(), os.environ["ADMIN_PASSWORD"]
    if not await db.users.find_one({"email": email}):
        await db.users.insert_one({"id": new_id(), "email": email, "name": "ORCHA", "role": "orcha",
                                   "password_hash": hash_password(pw), "created_at": now_iso()})


async def run_migrations(db):
    cur = await db.schema_version.find_one({"id": "schema"}) or {"version": 0}
    for v, fn in MIGRATIONS:
        if v > cur["version"] or v == 1:  # index creation is always safe to re-run
            await fn(db)
    if cur["version"] < SCHEMA_VERSION:
        await db.schema_version.update_one({"id": "schema"}, {"$set": {"version": SCHEMA_VERSION, "migrated_at": now_iso()}}, upsert=True)
    await seed_owner(db)
    return SCHEMA_VERSION


if __name__ == "__main__":
    from core import db
    print("schema version", asyncio.run(run_migrations(db)))
