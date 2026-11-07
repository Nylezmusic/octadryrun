#!/usr/bin/env python3
"""Build the portable OCTA release.
  python3 scripts/make_release.py stage     -> /app/release/OCTA-HYBRID-OS (sanitised copy, portable frontend)
  python3 scripts/make_release.py package   -> secret scan, SHA256SUMS, git commit + tag, ZIP, RELEASE_INFO.json
"""
import fnmatch
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "release"
STAGE = OUT / "OCTA-HYBRID-OS"
VERSION = (ROOT / "VERSION").read_text().strip()
TAG = f"v{VERSION}"
ARCHIVE = "OCTA_HYBRID_OS_BUILD_1.0_FULL.zip"
INCLUDE = ["backend", "frontend", "native", "docs", "scripts", "docker", "docker-compose.yml", "README.md", "VERSION", "CHANGELOG.md", ".env.example"]
EXCLUDE = ["node_modules", "build", "__pycache__", ".pytest_cache", ".env", ".env.*.local", "*.pyc", ".git", "test_reports", "release", ".emergent", "*.log"]
ZIP_EXCLUDE_DIRS = {"node_modules", "build", "__pycache__", ".pytest_cache"}
SECRET_KEYS = ["JWT_SECRET", "VAULT_MASTER_KEY", "ADMIN_PASSWORD", "EMERGENT_LLM_KEY"]
SECRET_PATTERNS = [r"sk-emergent-[A-Za-z0-9]+", r"phc_[A-Za-z0-9]{20,}", r"-----BEGIN (RSA |EC )?PRIVATE KEY-----", r"ghp_[A-Za-z0-9]{30,}", r"AKIA[0-9A-Z]{16}"]

GITIGNORE = """.env
backend/.env
frontend/.env
*.local
node_modules/
frontend/build/
__pycache__/
*.pyc
.pytest_cache/
out/
*.archive
.venv/
"""
GITATTRIBUTES = "* text=auto\n*.sh text eol=lf\n*.ps1 text eol=crlf\n*.png binary\n*.zip binary\n"


def ignored(name):
    return any(fnmatch.fnmatch(name, p) for p in EXCLUDE)


def stage():
    if STAGE.exists():
        shutil.rmtree(STAGE)
    STAGE.mkdir(parents=True)
    for item in INCLUDE:
        src = ROOT / item
        if src.is_dir():
            shutil.copytree(src, STAGE / item, ignore=lambda d, names: [n for n in names if ignored(n)])
        elif src.exists():
            shutil.copy2(src, STAGE / item)
    shutil.rmtree(STAGE / "scripts" / "release", ignore_errors=True)
    shutil.copy2(ROOT / "scripts" / "release" / "index.portable.html", STAGE / "frontend" / "public" / "index.html")
    pkg = json.loads((STAGE / "frontend" / "package.json").read_text())
    for section in ("dependencies", "devDependencies"):
        for k in [k for k in pkg.get(section, {}) if k.startswith("@emergentbase/")]:
            del pkg[section][k]
    lock = ROOT / "scripts" / "release" / "yarn.portable.lock"
    if lock.exists():
        shutil.copy2(lock, STAGE / "frontend" / "yarn.lock")
    pkg["name"], pkg["version"] = "octa-prism-desktop", VERSION.split("-")[0]
    (STAGE / "frontend" / "package.json").write_text(json.dumps(pkg, indent=2) + "\n")
    (STAGE / "frontend" / ".env.example").write_text("# Empty = same-origin (/api proxied by nginx). Dev: http://localhost:8001\nREACT_APP_BACKEND_URL=\n")
    shutil.copy2(ROOT / ".env.example", STAGE / "backend" / ".env.example")
    (STAGE / ".gitignore").write_text(GITIGNORE)
    (STAGE / ".gitattributes").write_text(GITATTRIBUTES)
    for f in (STAGE / "scripts").glob("*.sh"):
        f.chmod(0o755)
    for f in (STAGE / "native").rglob("*.sh"):
        f.chmod(0o755)
    print(f"staged → {STAGE}")


def text_files():
    for p in sorted(STAGE.rglob("*")):
        if p.is_file() and not (set(p.relative_to(STAGE).parts) & (ZIP_EXCLUDE_DIRS | {".git"})):
            yield p


def secret_scan():
    env = {}
    for line in (ROOT / "backend" / ".env").read_text().splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"')
    needles = [env[k] for k in SECRET_KEYS if env.get(k) and len(env[k]) >= 8]
    hits = []
    for p in text_files():
        try:
            t = p.read_text()
        except UnicodeDecodeError:
            continue
        for n in needles:
            if n in t:
                hits.append(f"{p.relative_to(STAGE)}: contains a live secret value")
        for pat in SECRET_PATTERNS:
            if re.search(pat, t):
                hits.append(f"{p.relative_to(STAGE)}: matches {pat}")
    if (STAGE / ".env").exists() or (STAGE / "backend" / ".env").exists() or (STAGE / "frontend" / ".env").exists():
        hits.append(".env file present")
    return hits


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git(*args):
    return subprocess.run(["git", *args], cwd=STAGE, check=True, capture_output=True, text=True).stdout.strip()


def package():
    hits = secret_scan()
    if hits:
        print("SECRET SCAN FAILED:\n" + "\n".join(hits))
        sys.exit(1)
    print("secret scan: clean")
    files = [p for p in text_files() if p.name != "SHA256SUMS.txt"]
    (STAGE / "SHA256SUMS.txt").write_text("".join(f"{sha(p)}  {p.relative_to(STAGE).as_posix()}\n" for p in files))
    shutil.rmtree(STAGE / ".git", ignore_errors=True)
    git("init", "-q", "-b", "main")
    git("config", "user.name", "OCTA Release")
    git("config", "user.email", "release@octa.local")
    git("add", "-A")
    git("commit", "-q", "-m", f"OCTA HYBRID OS {TAG} — OCTAVY PRISM Experimental Build 1.0")
    git("tag", "-a", TAG, "-m", f"OCTA HYBRID OS {TAG}")
    commit = git("rev-parse", "HEAD")
    tracked = git("ls-files").splitlines()
    archive = OUT / ARCHIVE
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(STAGE.rglob("*")):
            rel = p.relative_to(STAGE)
            if p.is_file() and not (set(rel.parts) & ZIP_EXCLUDE_DIRS):
                zi = zipfile.ZipInfo.from_file(p, f"OCTA-HYBRID-OS/{rel.as_posix()}")
                zi.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(zi, p.read_bytes())
    digest = sha(archive)
    (OUT / f"{ARCHIVE}.sha256").write_text(f"{digest}  {ARCHIVE}\n")
    info = {"archive": ARCHIVE, "sha256": digest, "size_bytes": archive.stat().st_size, "version": VERSION, "tag": TAG,
            "commit": commit, "branch": "main", "tracked_files": len(tracked), "built_at": datetime.now(timezone.utc).isoformat()}
    (OUT / "RELEASE_INFO.json").write_text(json.dumps(info, indent=2))
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    {"stage": stage, "package": package}[sys.argv[1]]()
