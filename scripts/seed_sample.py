#!/usr/bin/env python3
"""Insert safe, clearly-labelled sample data (no personal data). Idempotent. Run from backend/: python ../scripts/seed_sample.py"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from core import db, now_iso  # noqa: E402

SAMPLES = {
    "memories": [
        {"id": "sample-mem-1", "text": "[SAMPLE] ORCHA prefers concise status reports.", "tags": ["sample"], "source": "sample-data"},
        {"id": "sample-mem-2", "text": "[SAMPLE] Default CODY language is Python with pytest tests.", "tags": ["sample"], "source": "sample-data"},
    ],
    "hardware": [
        {"id": "sample-hw-1", "device": "[SAMPLE] QEMU q35 + OVMF virtual machine", "category": "vm", "status": "untested", "notes": "reference target"},
        {"id": "sample-hw-2", "device": "[SAMPLE] Minisforum mini-PC (x86_64)", "category": "desktop", "status": "untested", "notes": "planned test host"},
    ],
    "agents": [
        {"id": "sample-agent-1", "name": "SCRIBE", "purpose": "[SAMPLE] Summarises text", "system_prompt": "You summarise text into 3 bullet points.",
         "permissions": ["doc1.write"], "status": "configured", "created_by": "sample-data", "runs": 0},
    ],
    "documents": [
        {"id": "sample-doc-1", "title": "[SAMPLE] Welcome to DOC1", "content": "# Welcome\nThis is sample documentation.", "task_id": None, "author": "sample-data"},
    ],
}


async def main():
    n = 0
    for coll, docs in SAMPLES.items():
        for d in docs:
            r = await db[coll].update_one({"id": d["id"]}, {"$setOnInsert": {**d, "created_at": now_iso()}}, upsert=True)
            n += 1 if r.upserted_id else 0
    print(f"Inserted {n} sample records (existing ones left untouched).")


if __name__ == "__main__":
    asyncio.run(main())
