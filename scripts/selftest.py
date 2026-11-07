#!/usr/bin/env python3
"""OCTA self-test (stdlib only). Verifies health, auth, self-check, conflict protection, dependency ordering and approval gating.
Usage: python3 scripts/selftest.py --base http://localhost:8080   (credentials from env ADMIN_EMAIL / ADMIN_PASSWORD or --env FILE)"""
import argparse
import json
import os
import sys
import time
import uuid
import urllib.error
import urllib.request

R = []


def call(base, method, path, body=None, token=None):
    req = urllib.request.Request(base + "/api" + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json", **({"Authorization": f"Bearer {token}"} if token else {})})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"null")


def check(name, ok, detail=""):
    R.append((name, bool(ok), detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")


def load_env(path):
    if path and os.path.exists(path):
        for line in open(path):
            if "=" in line and not line.startswith("#"):
                k, v = line.strip().split("=", 1)
                os.environ.setdefault(k, v.strip('"'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://localhost:8080")
    ap.add_argument("--env", default="")
    a = ap.parse_args()
    load_env(a.env)
    base = a.base.rstrip("/")
    for _ in range(60):
        try:
            s, h = call(base, "GET", "/health")
            if s == 200:
                break
        except Exception:
            pass
        time.sleep(3)
    check("health endpoint", s == 200 and h["database"] and h["scheduler"], json.dumps(h))
    s, d = call(base, "POST", "/auth/login", {"email": os.environ.get("ADMIN_EMAIL", ""), "password": os.environ.get("ADMIN_PASSWORD", "")})
    check("owner login", s == 200, f"HTTP {s}")
    if s != 200:
        return finish()
    tok = d["token"]
    s, d = call(base, "POST", "/auth/login", {"email": f"nobody-{uuid.uuid4().hex[:6]}@x.test", "password": "wrong-pass"})
    check("bad credentials rejected", s == 401)
    s, d = call(base, "POST", "/system/selfcheck", None, tok)
    check("built-in self-check", s == 200 and d["passed"], ", ".join(f"{r['check']}={'ok' if r['passed'] else 'FAIL'}" for r in d.get("results", [])))
    s, d = call(base, "GET", "/registry", None, tok)
    check("registry has 23 components", s == 200 and d["total"] == 23)
    res = f"selftest:{uuid.uuid4().hex[:8]}"
    _, A = call(base, "POST", "/tasks", {"type": "diagnostic_sleep", "title": "selftest A", "params": {"seconds": 4, "resource": res}}, tok)
    _, B = call(base, "POST", "/tasks", {"type": "diagnostic_sleep", "title": "selftest B (conflicts with A)", "params": {"seconds": 1, "resource": res}}, tok)
    _, C = call(base, "POST", "/tasks", {"type": "diagnostic_sleep", "title": "selftest C (depends on A)", "params": {"seconds": 1, "resource": res + "-c"}, "depends_on": [A["id"]]}, tok)
    seen_pending = seen_waiting = overlap = False
    for _ in range(40):
        time.sleep(0.5)
        st = {k: call(base, "GET", f"/tasks/{t['id']}", None, tok)[1] for k, t in (("A", A), ("B", B), ("C", C))}
        seen_pending |= st["B"]["status"] == "pending_conflict"
        seen_waiting |= st["C"]["status"] == "waiting_dependency"
        overlap |= st["A"]["status"] == "running" and st["B"]["status"] == "running"
        if all(st[k]["status"] == "completed" for k in "ABC"):
            break
    check("conflicting task placed on pending list", seen_pending)
    check("conflicting tasks never ran simultaneously", not overlap and st["B"]["started_at"] >= st["A"]["finished_at"], f"A.finished={st['A']['finished_at']} B.started={st['B']['started_at']}")
    check("dependency waited for parent", seen_waiting and st["C"]["started_at"] >= st["A"]["finished_at"])
    check("all diagnostic tasks completed", all(st[k]["status"] == "completed" for k in "ABC"))
    _, D = call(base, "POST", "/tasks", {"type": "file_delete", "title": "selftest approval gate", "params": {"project": f"selftest-{uuid.uuid4().hex[:6]}"}}, tok)
    check("sensitive task requires ORCHA approval", D["status"] == "awaiting_approval")
    s, d = call(base, "POST", f"/tasks/{D['id']}/reject", None, tok)
    check("approval rejection recorded", s == 200 and d["status"] == "rejected")
    _, E = call(base, "POST", "/tasks", {"type": "image_generate", "title": "selftest planned component", "params": {}}, tok)
    check("planned component refused honestly", E["status"] == "denied")
    _, F = call(base, "POST", "/tasks", {"type": "web_fetch", "title": "selftest SSRF", "params": {"url": "http://127.0.0.1:8001/"}}, tok)
    check("SSRF target denied", F["status"] == "denied")
    s, d = call(base, "GET", "/doc1/logs?q=selftest&limit=50", None, tok)
    check("DOC1 recorded the self-test", s == 200 and len(d) > 0, f"{len(d)} entries")
    finish()


def finish():
    ok = sum(1 for r in R if r[1])
    print(f"\nSELFTEST RESULT: {ok}/{len(R)} passed")
    sys.exit(0 if ok == len(R) else 1)


if __name__ == "__main__":
    main()
