#!/usr/bin/env python3
"""Reset the ORCHA owner password offline (recovery). Run from backend/: python ../scripts/reset_owner_password.py <email>"""
import asyncio
import getpass
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from core import db, hash_password  # noqa: E402


async def main(email):
    pw = getpass.getpass("New password (min 8 chars): ")
    if len(pw) < 8:
        sys.exit("Password too short")
    r = await db.users.update_one({"email": email.lower(), "role": "orcha"}, {"$set": {"password_hash": hash_password(pw)}})
    await db.login_attempts.delete_many({"email": email.lower()})
    print("Password updated" if r.matched_count else "No owner account with that email")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
