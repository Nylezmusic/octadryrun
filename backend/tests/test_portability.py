"""Build 1.0 portability regression: /api/health, release info/download auth + integrity, settings validation."""
import os
import hashlib
import json
import uuid
from pathlib import Path
import pytest
import requests

BASE_URL = (os.environ.get("OCTA_TEST_URL") or os.environ.get("REACT_APP_BACKEND_URL") or "http://localhost:8001").rstrip("/")
API = f"{BASE_URL}/api"
ORCHA = {"email": os.environ.get("OCTA_ADMIN_EMAIL") or os.environ.get("ADMIN_EMAIL", ""), "password": os.environ.get("OCTA_ADMIN_PASSWORD") or os.environ.get("ADMIN_PASSWORD", "")}
RELEASE_INFO = Path(__file__).resolve().parents[2] / "release" / "RELEASE_INFO.json"
needs_release = pytest.mark.skipif(not RELEASE_INFO.exists(), reason="no release package built on this host (scripts/make_release.py)")


@pytest.fixture(scope="module")
def s():
    r = requests.post(f"{API}/auth/login", json=ORCHA, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed {r.status_code}")
    ss = requests.Session()
    ss.headers.update({"Authorization": f"Bearer {r.json()['token']}"})
    return ss


@pytest.fixture(scope="module")
def observer(s):
    email = f"test_obs_{uuid.uuid4().hex[:6]}@octa.os"
    u = s.post(f"{API}/authority/users", json={"email": email, "password": "ObserverPass1", "role": "observer"})
    assert u.status_code == 200, u.text
    tok = requests.post(f"{API}/auth/login", json={"email": email, "password": "ObserverPass1"}).json()["token"]
    yield {"Authorization": f"Bearer {tok}"}
    s.delete(f"{API}/authority/users/{u.json()['id']}")


# --- Health ---
def test_health_no_auth():
    r = requests.get(f"{API}/health", timeout=15)
    assert r.status_code == 200
    d = r.json()
    assert d["database"] is True and d["scheduler"] is True and d["schema_version"] == 2 and d["status"] == "ok"


# --- Release endpoints auth ---
def test_release_info_unauth_401():
    assert requests.get(f"{API}/system/release/info").status_code == 401
    assert requests.get(f"{API}/system/release/download").status_code == 401


def test_release_observer_403(observer):
    assert requests.get(f"{API}/system/release/info", headers=observer).status_code == 403
    assert requests.get(f"{API}/system/release/download", headers=observer).status_code == 403


@needs_release
def test_release_info_owner(s):
    r = s.get(f"{API}/system/release/info")
    assert r.status_code == 200
    d = r.json()
    exp = json.load(open(RELEASE_INFO))
    assert d["version"] == exp["version"] and d["tag"] == exp["tag"]
    assert d["commit"] == exp["commit"] and len(d["commit"]) == 40
    assert d["sha256"] == exp["sha256"]


@needs_release
def test_release_download_owner_integrity(s):
    r = s.get(f"{API}/system/release/download", timeout=60)
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("application/zip")
    sha = hashlib.sha256(r.content).hexdigest()
    exp = json.load(open(RELEASE_INFO))
    assert sha == exp["sha256"] == r.headers.get("x-sha256")
    assert len(r.content) == exp["size_bytes"]


# --- Settings validation (no provider switch here; done in UI test) ---
def test_settings_get_has_compat_provider(s):
    d = s.get(f"{API}/settings").json()
    assert "openai-compatible" in d["providers"]
    assert d["providers"]["openai-compatible"]["label"] == "OpenAI-compatible endpoint (local or remote)"
    assert "compat_url" in d["settings"] and "compat_model" in d["settings"]


def test_settings_invalid(s):
    assert s.put(f"{API}/settings", json={"provider": "nope"}).status_code == 400
    assert s.put(f"{API}/settings", json={"provider": "emergent-openai", "model": "bogus"}).status_code == 400


def test_settings_put_observer_403(observer):
    r = requests.put(f"{API}/settings", headers=observer, json={"provider": "emergent-openai", "model": "gpt-6-luna"})
    assert r.status_code == 403
