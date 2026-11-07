"""ORCHESTRA — queue, locks, conflict prevention, dependencies, approvals, retries, recovery."""
import asyncio
from core import db, now_iso, new_id, has_perm, audit, doc1, hub
from registry import BY_KEY
from workers import WORKERS, check_url
from llm import budget_ok

ACTIVE = ["queued", "pending_conflict", "waiting_dependency"]
TERMINAL_BAD = ("failed", "cancelled", "denied", "rejected", "blocked")


def step(stage, status, detail):
    return {"stage": stage, "status": status, "detail": detail, "ts": now_iso()}


async def emit(task_id):
    t = await db.tasks.find_one({"id": task_id}, {"_id": 0})
    await hub.broadcast({"type": "task", "task": t})
    return t


def summarize(t, result):
    s = result.get("summary", "")
    v = result.get("validation")
    if v:
        syn = [c for c in v["syntax"] if c["status"] != "not_checked"]
        ok = sum(1 for c in syn if c["status"] == "passed")
        s += f"\nSyntax checks: {ok}/{len(syn)} checked files passed. Runtime tests: {v['execution']['status'].upper()} — {v['execution']['detail'][:200]}"
    if result.get("output"):
        s += f"\n\n{result['output'][:1500]}"
    if result.get("memories"):
        s += "\n" + "\n".join(f"• {m}" for m in result["memories"])
    if result.get("text"):
        s += f"\n\n{result['text'][:600]}…"
    return s


class Orchestra:
    def __init__(self):
        self.held = {}
        self.running = {}
        self.lock = asyncio.Lock()
        self.loop_task = None

    async def start(self):
        await self.recover()
        self.loop_task = asyncio.create_task(self.loop())

    async def recover(self):
        stuck = await db.tasks.find({"status": "running"}, {"_id": 0, "id": 1, "title": 1}).to_list(500)
        for t in stuck:
            await db.tasks.update_one({"id": t["id"]}, {"$set": {"status": "queued"}, "$inc": {"retries": 1},
                                                        "$push": {"steps": step("ENGINE", "recovered", "Interrupted by restart; re-queued")}})
            await doc1("recovery", "ORCHESTRA", f"Recovered interrupted task '{t['title']}' after restart", t["id"])
        await db.locks.delete_many({})
        await doc1("system", "OCTA", f"System boot. Recovered {len(stuck)} interrupted task(s).")

    async def loop(self):
        while True:
            try:
                await self.tick()
            except Exception as e:  # keep scheduler alive
                print("ORCHESTRA tick error", e)
            await asyncio.sleep(1)

    async def gatekeeper(self, user, ttype, params):
        checks, spec = [], WORKERS.get(ttype)
        if not spec:
            return False, [step("GATEKEEPER", "denied", f"Unknown task type '{ttype}'")]
        comp = BY_KEY[spec["component"]]
        if comp["status"] == "planned" or not spec["fn"]:
            return False, [step("GATEKEEPER", "denied", f"{comp['name']} is PLANNED — not implemented in this build. Task refused honestly.")]
        if not has_perm(user, spec["perm"]):
            return False, [step("AUTHORITY", "denied", f"Role '{user['role']}' lacks permission '{spec['perm']}'")]
        checks.append(step("AUTHORITY", "passed", f"Role '{user['role']}' holds '{spec['perm']}'"))
        if spec["llm"] and not await budget_ok():
            return False, checks + [step("GATEKEEPER", "denied", "PIGGYBANK token budget exhausted")]
        if ttype == "web_fetch":
            err = check_url(params.get("url"))
            if err:
                return False, checks + [step("GATEKEEPER", "denied", err)]
        checks.append(step("GATEKEEPER", "passed", "Policy checks passed" + (" — SENSITIVE: requires ORCHA approval" if spec["sensitive"] else "")))
        return True, checks

    async def create(self, user, ttype, title, params, conversation_id=None, depends_on=None, origin="api"):
        params = params or {}
        steps = [step("MARIN", "done", "Interpreted natural-language request")] if origin == "marin" else []
        steps.append(step("ORCHESTRA", "done", f"Structured task created (origin: {origin})"))
        ok, checks = await self.gatekeeper(user, ttype, params)
        steps += checks
        spec = WORKERS.get(ttype)
        status = "denied" if not ok else ("awaiting_approval" if spec["sensitive"] else "queued")
        task = {"id": new_id(), "type": ttype, "title": (title or ttype)[:140], "params": params,
                "worker": spec["component"] if spec else None, "resources": spec["res"](params) if spec else [],
                "depends_on": depends_on or [], "status": status, "sensitive": bool(spec and spec["sensitive"]),
                "created_by": user["email"], "conversation_id": conversation_id, "retries": 0, "max_retries": 1,
                "steps": steps, "result": None, "error": None, "conflict_with": [],
                "created_at": now_iso(), "started_at": None, "finished_at": None}
        await db.tasks.insert_one(dict(task))
        await audit(user["email"], f"task.create:{ttype}", "allowed" if ok else "denied", checks[-1]["detail"] if checks else "")
        await doc1("denied" if not ok else "planned", "ORCHESTRA", f"Task '{task['title']}' → {status}", task["id"], {"type": ttype})
        await emit(task["id"])
        return task

    async def tick(self):
        async with self.lock:
            pending = await db.tasks.find({"status": {"$in": ACTIVE}}, {"_id": 0}).sort("created_at", 1).to_list(500)
            reserved = set()
            for t in pending:
                res = set(t["resources"])
                if t["depends_on"]:
                    deps = await db.tasks.find({"id": {"$in": t["depends_on"]}}, {"_id": 0, "id": 1, "status": 1}).to_list(50)
                    if any(d["status"] in TERMINAL_BAD for d in deps) or len(deps) < len(t["depends_on"]):
                        await self._set(t, "blocked", step("ORCHESTRA", "blocked", "A dependency failed, was cancelled or does not exist"))
                        continue
                    if any(d["status"] != "completed" for d in deps):
                        if t["status"] != "waiting_dependency":
                            await self._set(t, "waiting_dependency", step("ORCHESTRA", "waiting", "Waiting for dependencies to complete"))
                        reserved |= res
                        continue
                conflicts = sorted({self.held[r] for r in res if r in self.held})
                if conflicts or res & reserved:
                    if t["status"] != "pending_conflict":
                        await self._set(t, "pending_conflict", step("ORCHESTRA", "pending", f"Conflict on {sorted(res)} — placed on pending list"), {"conflict_with": conflicts})
                    reserved |= res
                    continue
                for r in res:
                    self.held[r] = t["id"]
                if res:
                    await db.locks.insert_many([{"resource": r, "task_id": t["id"], "title": t["title"], "acquired_at": now_iso()} for r in res])
                await self._set(t, "running", step("ENGINE", "running", f"Locks acquired {sorted(res) or '[none]'}; dispatched to {t['worker']}"),
                                {"started_at": now_iso(), "conflict_with": []})
                self.running[t["id"]] = asyncio.create_task(self._run(t))

    async def _set(self, t, status, st, extra=None):
        await db.tasks.update_one({"id": t["id"]}, {"$set": {"status": status, **(extra or {})}, "$push": {"steps": st}})
        await emit(t["id"])

    async def _run(self, t):
        spec = WORKERS[t["type"]]

        async def ctx(stage, status, detail):
            await db.tasks.update_one({"id": t["id"]}, {"$push": {"steps": step(stage, status, detail)}})
            await emit(t["id"])
        final = None
        try:
            result = await asyncio.wait_for(spec["fn"](t, ctx), timeout=240)
            steps = [step(t["worker"], "done", result.get("summary", ""))]
            if result.get("validation"):
                ex = result["validation"]["execution"]
                steps.append(step("UNIVERSAL_EXECUTOR", ex["status"], ex["detail"][:300]))
            steps += [step("DOC1", "recorded", "Execution record persisted"), step("MARIN", "reported", "Result delivered to ORCHA")]
            await db.tasks.update_one({"id": t["id"]}, {"$set": {"status": "completed", "result": result, "finished_at": now_iso()},
                                                        "$push": {"steps": {"$each": steps}}})
            await doc1("execution", t["worker"], f"EXECUTED '{t['title']}': {result.get('summary', '')}", t["id"], {"type": t["type"]})
            final = ("completed", summarize(t, result))
        except asyncio.CancelledError:
            await db.tasks.update_one({"id": t["id"]}, {"$set": {"status": "cancelled", "finished_at": now_iso()},
                                                        "$push": {"steps": step("ENGINE", "cancelled", "Cancelled while running")}})
            await doc1("decision", "ORCHESTRA", f"Running task '{t['title']}' cancelled", t["id"])
            final = ("cancelled", "Task was cancelled while running.")
        except Exception as e:
            err = f"{type(e).__name__}: {e}"[:600]
            cur = await db.tasks.find_one({"id": t["id"]}, {"_id": 0, "retries": 1, "max_retries": 1})
            if cur["retries"] < cur["max_retries"] and not isinstance(e, PermissionError):
                await db.tasks.update_one({"id": t["id"]}, {"$set": {"status": "queued", "error": err}, "$inc": {"retries": 1},
                                                            "$push": {"steps": step("ENGINE", "retrying", f"Attempt failed ({err}); automatic retry scheduled")}})
            else:
                await db.tasks.update_one({"id": t["id"]}, {"$set": {"status": "failed", "error": err, "finished_at": now_iso()},
                                                            "$push": {"steps": step("ENGINE", "failed", err)}})
                await doc1("execution", t["worker"], f"FAILED '{t['title']}': {err}", t["id"])
                final = ("failed", f"Task failed: {err}")
        finally:
            for r in t["resources"]:
                if self.held.get(r) == t["id"]:
                    del self.held[r]
            await db.locks.delete_many({"task_id": t["id"]})
            self.running.pop(t["id"], None)
            await emit(t["id"])
        if final and t.get("conversation_id"):
            icon = {"completed": "✓", "failed": "✕", "cancelled": "■"}[final[0]]
            await db.messages.insert_one({"id": new_id(), "conversation_id": t["conversation_id"], "role": "marin", "task_id": t["id"],
                                          "content": f"{icon} [{t['worker']}] {t['title']} — {final[0].upper()}\n{final[1]}", "ts": now_iso()})
            await hub.broadcast({"type": "message", "conversation_id": t["conversation_id"]})

    async def act(self, user, task_id, action):
        t = await db.tasks.find_one({"id": task_id}, {"_id": 0})
        if not t:
            return None, "Task not found"
        who = user["email"]
        if action == "approve" and t["status"] == "awaiting_approval":
            ok, checks = await self.gatekeeper(user, t["type"], t["params"])
            if not ok:
                await self._set(t, "denied", checks[-1], {"finished_at": now_iso()})
                return await db.tasks.find_one({"id": task_id}, {"_id": 0}), None
            await self._set(t, "queued", step("ORCHA", "approved", f"Approved by {who}"))
        elif action == "reject" and t["status"] == "awaiting_approval":
            await self._set(t, "rejected", step("ORCHA", "rejected", f"Rejected by {who}"), {"finished_at": now_iso()})
        elif action == "cancel" and t["status"] in ACTIVE + ["awaiting_approval", "blocked"]:
            await self._set(t, "cancelled", step("ORCHA", "cancelled", f"Cancelled by {who}"), {"finished_at": now_iso()})
        elif action == "cancel" and t["status"] == "running" and t["id"] in self.running:
            self.running[t["id"]].cancel()
        elif action == "retry" and t["status"] in ("failed", "cancelled", "blocked"):
            await self._set(t, "queued", step("ORCHA", "retry", f"Manual retry by {who}"), {"error": None, "retries": 0, "finished_at": None})
        else:
            return None, f"Cannot {action} a task in status '{t['status']}'"
        await audit(who, f"task.{action}", "allowed", t["title"], "ORCHESTRA")
        await doc1("decision", who, f"{action.upper()} task '{t['title']}'", task_id)
        return await db.tasks.find_one({"id": task_id}, {"_id": 0}), None


orchestra = Orchestra()
