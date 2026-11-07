"""OCTA HYBRID OS backend regression tests (auth, authority, orchestra, approvals, vault, doc1, memory, misc)."""
import os
import time
import uuid
import pytest
import requests

BASE_URL = (os.environ.get("OCTA_TEST_URL") or os.environ.get("REACT_APP_BACKEND_URL") or "http://localhost:8001").rstrip("/")
API = f"{BASE_URL}/api"
ORCHA = {"email": os.environ.get("OCTA_ADMIN_EMAIL") or os.environ.get("ADMIN_EMAIL", ""), "password": os.environ.get("OCTA_ADMIN_PASSWORD") or os.environ.get("ADMIN_PASSWORD", "")}


def login(email, password):
    return requests.post(f"{API}/auth/login", json={"email": email, "password": password}, timeout=30)


@pytest.fixture(scope="session")
def tok():
    r = login(**ORCHA)
    if r.status_code != 200:
        pytest.skip(f"ORCHA login failed {r.status_code}")
    return r.json()["token"]


@pytest.fixture(scope="session")
def s(tok):
    ss = requests.Session()
    ss.headers.update({"Authorization": f"Bearer {tok}"})
    return ss


def wait_status(s, tid, statuses, timeout=40):
    end = time.time() + timeout
    t = None
    while time.time() < end:
        t = s.get(f"{API}/tasks/{tid}").json()
        if t["status"] in statuses:
            return t
        time.sleep(0.7)
    return t


def mk(s, ttype, params=None, depends_on=None, title=""):
    r = s.post(f"{API}/tasks", json={"type": ttype, "title": title or f"TEST_{ttype}", "params": params or {}, "depends_on": depends_on or []})
    assert r.status_code == 200, r.text
    return r.json()


# --- Auth ---
class TestAuth:
    def test_login_ok(self):
        r = login(**ORCHA)
        assert r.status_code == 200
        d = r.json()
        assert d["user"]["role"] == "orcha" and "password_hash" not in d["user"] and d["token"]

    def test_wrong_password(self):
        r = login(ORCHA["email"], "wrong-pass-xx")
        assert r.status_code == 401
        # immediately clear counter by successful login
        assert login(**ORCHA).status_code == 200

    def test_lockout_fake_email(self):
        email = f"test_lock_{uuid.uuid4().hex[:6]}@octa.os"
        codes = [login(email, "nope").status_code for _ in range(5)]
        assert codes == [401] * 5
        assert login(email, "nope").status_code == 429

    def test_me_and_unauth(self, s):
        assert s.get(f"{API}/auth/me").json()["permissions"] == ["*"]
        assert requests.get(f"{API}/auth/me").status_code == 401

    def test_bcrypt_hash_format(self):
        from pathlib import Path
        from pymongo import MongoClient
        from dotenv import dotenv_values
        env = {**dotenv_values(Path(__file__).resolve().parent.parent / ".env"), **{k: os.environ[k] for k in ("MONGO_URL", "DB_NAME") if k in os.environ}}
        if not env.get("MONGO_URL"):
            pytest.skip("MONGO_URL not available to the test process")
        u = MongoClient(env["MONGO_URL"])[env["DB_NAME"]].users.find_one({"email": ORCHA["email"]})
        assert u["password_hash"].startswith("$2b$")


# --- Registry / misc ---
class TestMisc:
    def test_registry(self, s):
        d = s.get(f"{API}/registry").json()
        assert d["total"] == 23 and len(d["components"]) == 23
        vb = [c for c in d["components"] if c["key"] == "VISUAL_BOT"][0]
        assert vb["status"] == "planned"

    def test_selfcheck(self, s):
        d = s.post(f"{API}/system/selfcheck").json()
        assert d["passed"] is True, d

    def test_export_source(self, s):
        r = s.get(f"{API}/system/export-source")
        assert r.status_code == 200 and r.content[:2] == b"PK"

    def test_piggybank(self, s):
        d = s.get(f"{API}/piggybank").json()
        assert "total_tokens" in d and "budget" in d

    def test_doc1_logs_and_exports(self, s):
        assert isinstance(s.get(f"{API}/doc1/logs", params={"kind": "system"}).json(), list)
        assert all(l["kind"] == "system" for l in s.get(f"{API}/doc1/logs", params={"kind": "system"}).json())
        assert isinstance(s.get(f"{API}/doc1/logs", params={"q": "boot"}).json(), list)
        h = s.post(f"{API}/doc1/handoff").json()
        assert h["content"].startswith("# OCTA Session Handoff")
        for fmt, ct in [("txt", "text/plain"), ("json", "application/json"), ("zip", "application/zip")]:
            r = s.get(f"{API}/doc1/export", params={"fmt": fmt})
            assert r.status_code == 200 and ct in r.headers["content-type"] and "attachment" in r.headers["content-disposition"]

    def test_doc1_invalid_regex(self, s):
        r = s.get(f"{API}/doc1/logs", params={"q": "("})
        assert r.status_code == 200, f"invalid regex search returns {r.status_code}"

    def test_memory_crud(self, s):
        m = s.post(f"{API}/memory", json={"text": "TEST_zebrafruit memo", "tags": ["t"]}).json()
        found = s.get(f"{API}/memory", params={"q": "zebrafruit"}).json()
        assert any(x["id"] == m["id"] for x in found)
        assert s.delete(f"{API}/memory/{m['id']}").json()["ok"]
        assert not any(x["id"] == m["id"] for x in s.get(f"{API}/memory").json())

    def test_devices(self, s):
        d = s.post(f"{API}/devices/register", json={"fingerprint": "TEST_fp_" + uuid.uuid4().hex[:6], "platform": "pytest"}).json()
        assert s.post(f"{API}/devices/{d['id']}/trust", json={"trusted": True}).json()["ok"]
        assert [x for x in s.get(f"{API}/devices").json() if x["id"] == d["id"]][0]["trusted"] is True
        s.delete(f"{API}/devices/{d['id']}")


# --- ORCHESTRA ---
class TestOrchestra:
    def test_conflict_and_dependency(self, s):
        res = "TEST_res_" + uuid.uuid4().hex[:6]
        a = mk(s, "diagnostic_sleep", {"seconds": 5, "resource": res})
        b = mk(s, "diagnostic_sleep", {"seconds": 1, "resource": res})
        c = mk(s, "diagnostic_sleep", {"seconds": 1, "resource": res + "_c"}, depends_on=[a["id"]])
        ta = wait_status(s, a["id"], ["running"], 10)
        assert ta["status"] == "running"
        time.sleep(1.5)
        tb, tc = s.get(f"{API}/tasks/{b['id']}").json(), s.get(f"{API}/tasks/{c['id']}").json()
        assert tb["status"] == "pending_conflict" and tc["status"] == "waiting_dependency"
        # B never running while A running
        while s.get(f"{API}/tasks/{a['id']}").json()["status"] == "running":
            assert s.get(f"{API}/tasks/{b['id']}").json()["status"] != "running"
            time.sleep(0.5)
        for t in (a, b, c):
            assert wait_status(s, t["id"], ["completed"], 20)["status"] == "completed"
        fa, fb = s.get(f"{API}/tasks/{a['id']}").json(), s.get(f"{API}/tasks/{b['id']}").json()
        assert fb["started_at"] >= fa["finished_at"]

    def test_cancel_running_retry_and_blocked_dependency(self, s):
        a = mk(s, "diagnostic_sleep", {"seconds": 20, "resource": "TEST_cx_" + uuid.uuid4().hex[:6]})
        assert wait_status(s, a["id"], ["running"], 10)["status"] == "running"
        d = mk(s, "diagnostic_sleep", {"seconds": 1, "resource": "TEST_dx"}, depends_on=[a["id"]])
        r = s.post(f"{API}/tasks/{a['id']}/cancel")
        assert r.status_code == 200
        assert wait_status(s, a["id"], ["cancelled"], 10)["status"] == "cancelled"
        assert wait_status(s, d["id"], ["blocked"], 10)["status"] == "blocked"
        # dependency that does not exist -> blocked
        x = mk(s, "diagnostic_sleep", {"seconds": 1}, depends_on=[str(uuid.uuid4())])
        assert wait_status(s, x["id"], ["blocked"], 10)["status"] == "blocked"
        # retry cancelled
        r = s.post(f"{API}/tasks/{a['id']}/retry")
        assert r.status_code == 200 and r.json()["status"] == "queued"
        assert wait_status(s, a["id"], ["running"], 10)["status"] == "running"
        s.post(f"{API}/tasks/{a['id']}/cancel")
        # invalid action / bad state
        assert s.post(f"{API}/tasks/{x['id']}/approve").status_code == 409
        assert s.post(f"{API}/tasks/{x['id']}/frobnicate").status_code == 400
        assert s.post(f"{API}/tasks/{uuid.uuid4()}/cancel").status_code == 404

    def test_planned_and_unknown_denied(self, s):
        assert mk(s, "image_generate", {"prompt": "TEST cat"})["status"] == "denied"
        assert mk(s, "nonexistent_type")["status"] == "denied"

    def test_web_fetch(self, s):
        t = mk(s, "web_fetch", {"url": "https://example.com"})
        t = wait_status(s, t["id"], ["completed", "failed"], 30)
        assert t["status"] == "completed" and t["result"]["status_code"] == 200
        assert mk(s, "web_fetch", {"url": "http://127.0.0.1"})["status"] == "denied"
        assert mk(s, "web_fetch", {"url": "http://169.254.169.254/latest"})["status"] == "denied"

    def test_bootcoder(self, s):
        t = mk(s, "boot_script", {"arch": "x86_64", "hostname": "test-host"})
        t = wait_status(s, t["id"], ["completed", "failed"], 40)
        assert t["status"] == "completed", t.get("error")
        v = t["result"]["validation"]
        sh = [c for c in v["syntax"] if c["check"] == "bash -n"]
        assert sh and all(c["status"] == "passed" for c in sh)
        assert v["execution"]["status"] == "unavailable"


# --- Approvals ---
class TestApprovals:
    def test_file_delete_approve_and_reject(self, s):
        proj = "test-nonexistent-" + uuid.uuid4().hex[:6]
        t = s.post(f"{API}/files/projects/{proj}/delete").json()
        assert t["status"] == "awaiting_approval"
        assert s.post(f"{API}/tasks/{t['id']}/approve").status_code == 200
        assert wait_status(s, t["id"], ["completed"], 15)["status"] == "completed"
        t2 = s.post(f"{API}/files/projects/{proj}/delete").json()
        r = s.post(f"{API}/tasks/{t2['id']}/reject")
        assert r.status_code == 200 and r.json()["status"] == "rejected"


# --- VAULT ---
class TestVault:
    def test_vault_flow(self, s):
        name = "TEST_secret_" + uuid.uuid4().hex[:6]
        assert s.post(f"{API}/vault", json={"name": name, "value": "s3cr3t-val"}).status_code == 200
        assert s.post(f"{API}/vault", json={"name": name, "value": "x"}).status_code == 409
        lst = s.get(f"{API}/vault").json()
        row = [x for x in lst if x["name"] == name][0]
        assert "ciphertext" not in row and "value" not in row and "s3cr3t-val" not in str(lst)
        assert s.post(f"{API}/vault/{name}/reveal", json={"password": "wrong"}).status_code == 401
        r = s.post(f"{API}/vault/{name}/reveal", json={"password": ORCHA["password"]})
        assert r.status_code == 200 and r.json()["value"] == "s3cr3t-val"
        t = s.post(f"{API}/vault/{name}/delete").json()
        assert t["status"] == "awaiting_approval"
        s.post(f"{API}/tasks/{t['id']}/approve")
        assert wait_status(s, t["id"], ["completed"], 15)["status"] == "completed"
        assert not any(x["name"] == name for x in s.get(f"{API}/vault").json())


# --- AUTHORITY / observer ---
class TestObserver:
    def test_observer_least_privilege(self, s):
        email = f"test_obs_{uuid.uuid4().hex[:6]}@octa.os"
        u = s.post(f"{API}/authority/users", json={"email": email, "password": "ObserverPass1", "role": "observer"})
        assert u.status_code == 200, u.text
        uid = u.json()["id"]
        try:
            ot = login(email, "ObserverPass1").json()["token"]
            h = {"Authorization": f"Bearer {ot}"}
            r = requests.post(f"{API}/tasks", headers=h, json={"type": "code_generate", "params": {"project": "x"}})
            assert r.status_code == 403  # lacks task.create
            assert requests.get(f"{API}/vault", headers=h).status_code == 403
            assert requests.post(f"{API}/marin/chat", headers=h, json={"message": "hi"}).status_code == 403
            assert requests.get(f"{API}/tasks", headers=h).status_code == 200
            aud = s.get(f"{API}/security/audit", params={"result": "denied"}).json()
            assert any(a["actor"] == email for a in aud)
        finally:
            s.delete(f"{API}/authority/users/{uid}")

    def test_operator_code_vs_vault(self, s):
        email = f"test_op_{uuid.uuid4().hex[:6]}@octa.os"
        uid = s.post(f"{API}/authority/users", json={"email": email, "password": "OperatorPass1", "role": "operator"}).json()["id"]
        try:
            h = {"Authorization": f"Bearer {login(email, 'OperatorPass1').json()['token']}"}
            r = requests.post(f"{API}/tasks", headers=h, json={"type": "file_delete", "params": {"project": "x"}})
            assert r.status_code == 200 and r.json()["status"] == "denied"
            assert requests.post(f"{API}/vault/x/reveal", headers=h, json={"password": "x"}).status_code == 403
        finally:
            s.delete(f"{API}/authority/users/{uid}")


# --- MARIN (1 LLM call) ---
class TestMarin:
    def test_purple_cat_denied(self, s):
        r = s.post(f"{API}/marin/chat", json={"message": "create an image of a purple cat"}, timeout=120)
        assert r.status_code == 200
        d = r.json()
        if d.get("error"):
            pytest.skip(f"No AI provider reachable: {d['reply'][:120]}")
        assert d.get("reply")
        assert d["task"] is not None and d["task"]["type"] == "image_generate" and d["task"]["status"] == "denied"
        s.delete(f"{API}/marin/conversations/{d['conversation_id']}")
