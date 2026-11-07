"""Specialised workers. Each returns a result dict; raised exceptions mark the task failed (with retries)."""
import ast
import os
import re
import sys
import json
import shutil
import socket
import asyncio
import resource
import tempfile
import ipaddress
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlparse
import httpx
from core import db, now_iso, new_id, vault_encrypt  # noqa: F401
from llm import complete, extract_json

NATIVE_DIR = Path(__file__).parent.parent / "native"
BLOCKED = r"(os|sys|subprocess|socket|shutil|ctypes|multiprocessing|threading|requests|urllib|http|pathlib|signal|asyncio|importlib|pickle|builtins|io|tempfile|glob|marshal|inspect|gc|code|codeop|runpy|zipimport|resource|pty|fcntl)"
SAFE_BLOCK = re.compile(rf"(\bimport\s+{BLOCKED}\b|\bfrom\s+{BLOCKED}\b|__import__|\beval\s*\(|\bexec\s*\(|\bopen\s*\(|\bcompile\s*\(|globals\s*\(|__builtins__|\bgetattr\s*\(|\bsetattr\s*\(|__class__|__subclasses__|__globals__|__dict__|\bvars\s*\()")


def slug(v):
    return re.sub(r"[^a-z0-9]+", "-", (v or "untitled").lower()).strip("-")[:48] or "untitled"


def safe_path(p):
    p = os.path.normpath(p or "").lstrip("/")
    return None if p.startswith("..") or not p or p == "." else p


async def save_file(project, path, content, task_id):
    ex = await db.files.find_one({"project": project, "path": path}, {"_id": 0, "id": 1, "version": 1})
    if ex:
        await db.files.update_one({"id": ex["id"]}, {"$set": {"content": content, "version": ex["version"] + 1, "updated_at": now_iso(), "task_id": task_id}})
    else:
        await db.files.insert_one({"id": new_id(), "project": project, "path": path, "content": content, "version": 1,
                                   "task_id": task_id, "created_at": now_iso(), "updated_at": now_iso()})


async def run_proc(args, cwd, timeout=15):
    def limits():
        resource.setrlimit(resource.RLIMIT_CPU, (timeout, timeout))
        resource.setrlimit(resource.RLIMIT_AS, (1 << 30, 1 << 30))
    p = await asyncio.create_subprocess_exec(*args, cwd=cwd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
                                             env={"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1", "HOME": cwd}, preexec_fn=limits)
    try:
        out, _ = await asyncio.wait_for(p.communicate(), timeout + 3)
    except asyncio.TimeoutError:
        p.kill()
        return -9, "timeout"
    return p.returncode, out.decode(errors="replace")[-4000:]


async def validate(files):
    checks, node = [], shutil.which("node")
    with tempfile.TemporaryDirectory() as d:
        for f in files:
            full = Path(d) / f["path"]
            full.parent.mkdir(parents=True, exist_ok=True)
            full.write_text(f["content"])
        for f in files:
            path, ext = f["path"], Path(f["path"]).suffix.lower()
            c = {"path": path, "check": None, "status": "not_checked", "detail": "No validator for this file type"}
            if ext == ".py":
                c["check"] = "python ast.parse"
                try:
                    ast.parse(f["content"])
                    c.update(status="passed", detail="Syntax OK")
                except SyntaxError as e:
                    c.update(status="failed", detail=f"{e.msg} (line {e.lineno})")
            elif ext in (".js", ".mjs", ".cjs") and node:
                c["check"] = "node --check"
                rc, out = await run_proc([node, "--check", str(Path(d) / path)], d, 10)
                c.update(status="passed" if rc == 0 else "failed", detail="Syntax OK" if rc == 0 else out[-600:])
            elif ext == ".json":
                c["check"] = "json.loads"
                try:
                    json.loads(f["content"])
                    c.update(status="passed", detail="Valid JSON")
                except ValueError as e:
                    c.update(status="failed", detail=str(e))
            elif ext in (".html", ".htm"):
                c["check"] = "html.parser"
                HTMLParser().feed(f["content"])
                c.update(status="passed", detail="Parsed (lenient parser)")
            elif ext == ".sh":
                c["check"] = "bash -n"
                rc, out = await run_proc(["/bin/bash", "-n", str(Path(d) / path)], d, 10)
                c.update(status="passed" if rc == 0 else "failed", detail="Syntax OK" if rc == 0 else out[-600:])
            checks.append(c)
        py = [f for f in files if f["path"].endswith(".py")]
        tests = [f for f in py if Path(f["path"]).name.startswith("test_")]
        if not tests:
            execution = {"status": "unavailable", "detail": "No test files were generated; runtime tests not performed."}
        elif any(c["status"] == "failed" for c in checks if c["path"].endswith(".py")):
            execution = {"status": "skipped", "detail": "Syntax errors present; tests not executed."}
        elif any(SAFE_BLOCK.search(f["content"]) for f in py):
            execution = {"status": "not_executed", "detail": "GATEKEEPER sandbox policy: code uses blocked modules/builtins (os, subprocess, network, file IO...). Tests were NOT run."}
        else:
            rc, out = await run_proc([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", d], d, 20)
            execution = {"status": "passed" if rc == 0 else "failed", "detail": out, "runner": "pytest (rlimit sandbox: 20s CPU, 1GB)"}
    return {"syntax": checks, "execution": execution}


CODY_SYSTEM = """You are CODY, the coding worker of OCTA HYBRID OS.
Return ONLY a JSON object: {"summary": string, "files": [{"path": string, "content": string}]}.
Rules: at most 6 files, relative paths, small and complete code. When you write Python logic, also include a pytest file
named test_<module>.py that tests pure functions and imports only the module under test plus safe stdlib modules
(math, json, re, datetime, collections, itertools, functools, dataclasses, typing). Avoid os, sys, subprocess, network, file IO in testable modules. Never include secrets."""


async def cody(task, ctx):
    p = task["params"]
    project = slug(p.get("project") or task["title"])
    existing = await db.files.find({"project": project}, {"_id": 0, "path": 1, "content": 1}).to_list(20)
    ctx_files = "".join(f"\n--- {f['path']} ---\n{f['content'][:1500]}" for f in existing)[:6000]
    prompt = f"Project: {project}\nInstructions: {p.get('instructions') or task['title']}\n"
    if ctx_files:
        prompt += f"\nExisting project files (modify/extend as needed):{ctx_files}"
    await ctx("WORKER", "running", f"CODY requesting source from LLM for project '{project}'")
    data = extract_json(await complete(CODY_SYSTEM, prompt, task["created_by"], "cody.codegen"))
    files = [{"path": safe_path(f.get("path")), "content": str(f.get("content", ""))} for f in data.get("files", [])[:8]]
    files = [f for f in files if f["path"]]
    if not files:
        raise ValueError("CODY produced no files")
    for f in files:
        await save_file(project, f["path"], f["content"], task["id"])
    await ctx("WORKER", "done", f"{len(files)} files written to workspace '{project}'")
    validation = await validate(files)
    return {"summary": data.get("summary", ""), "project": project, "files": [f["path"] for f in files], "validation": validation}


async def doc_writer(task, ctx):
    p = task["params"]
    title = p.get("title") or task["title"]
    content = await complete("You are DOC1, the documentation engine of OCTA HYBRID OS. Write clear, well-structured Markdown. No preamble.",
                             f"Title: {title}\nInstructions: {p.get('instructions') or title}", task["created_by"], "doc1.write")
    doc = {"id": new_id(), "title": title, "content": content, "task_id": task["id"], "created_at": now_iso(), "author": "DOC1"}
    await db.documents.insert_one(doc)
    return {"summary": f"Document '{title}' written ({len(content)} chars)", "document_id": doc["id"]}


async def memory_store(task, ctx):
    text = (task["params"].get("text") or "").strip()
    if not text:
        raise ValueError("Nothing to remember")
    await db.memories.insert_one({"id": new_id(), "text": text, "tags": task["params"].get("tags", []), "source": f"task:{task['id']}", "created_at": now_iso()})
    return {"summary": f"Stored memory: {text[:120]}"}


async def search_memories(q, limit=5):
    words = [w for w in re.findall(r"\w+", (q or "").lower()) if len(w) > 2]
    mems = await db.memories.find({}, {"_id": 0}).sort("created_at", -1).to_list(500)
    if not words:
        return mems[:limit]
    scored = [(sum(m["text"].lower().count(w) for w in words), m) for m in mems]
    return [m for s, m in sorted(scored, key=lambda x: -x[0]) if s > 0][:limit]


async def memory_recall(task, ctx):
    found = await search_memories(task["params"].get("query", ""))
    return {"summary": f"Found {len(found)} memories", "memories": [m["text"] for m in found]}


class _Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title, self.parts, self._skip, self._in_title = "", [], 0, False

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript"):
            self._skip += 1
        self._in_title = tag == "title"

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript") and self._skip:
            self._skip -= 1
        self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        elif not self._skip and data.strip():
            self.parts.append(data.strip())


def check_url(url):
    u = urlparse(url or "")
    if u.scheme not in ("http", "https") or not u.hostname:
        return "Only http(s) URLs are allowed"
    try:
        for info in socket.getaddrinfo(u.hostname, None):
            ip = ipaddress.ip_address(info[4][0])
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
                return f"Blocked internal address {ip} (SSRF policy)"
    except socket.gaierror:
        return "Host could not be resolved"
    return None


async def web_fetch(task, ctx):
    url = task["params"].get("url", "")
    err = check_url(url)
    if err:
        raise PermissionError(err)
    async with httpx.AsyncClient(timeout=20, follow_redirects=False, headers={"User-Agent": "NYLEZ-Browser/1.0 (OCTA)"}) as c:
        r = await c.get(url)
    parser = _Text()
    parser.feed(r.text[:2_000_000])
    text = " ".join(parser.parts)
    return {"summary": f"Fetched {url} — HTTP {r.status_code}, title: {parser.title.strip()[:120] or 'n/a'}",
            "status_code": r.status_code, "title": parser.title.strip(), "text": text[:4000], "url": url}


async def boot_script(task, ctx):
    arch = task["params"].get("arch", "x86_64")
    if arch not in ("x86_64", "aarch64"):
        raise ValueError("arch must be x86_64 or aarch64")
    host = slug(task["params"].get("hostname") or "octa-prism")
    files = []
    for f in sorted(NATIVE_DIR.rglob("*")):
        if f.is_file():
            content = f.read_text().replace("{{ARCH}}", arch).replace("{{HOSTNAME}}", host)
            files.append({"path": str(f.relative_to(NATIVE_DIR)), "content": content})
            await save_file("octa-native", files[-1]["path"], content, task["id"])
    validation = await validate(files)
    validation["execution"] = {"status": "unavailable", "detail": "Image build/VM boot not performed: qemu, mkosi and debootstrap are not installed in this environment. Run scripts on your own Linux host."}
    return {"summary": f"Bootcoder kit generated for {arch} ({len(files)} files) in project 'octa-native'", "project": "octa-native",
            "files": [f["path"] for f in files], "validation": validation}


async def file_delete(task, ctx):
    p = task["params"]
    q = {"project": slug(p.get("project"))}
    if p.get("path"):
        q["path"] = p["path"]
    r = await db.files.delete_many(q)
    return {"summary": f"Deleted {r.deleted_count} file(s) from '{q['project']}'"}


async def vault_delete(task, ctx):
    r = await db.vault.delete_one({"name": task["params"].get("name")})
    if not r.deleted_count:
        raise ValueError("Secret not found")
    return {"summary": f"Secret '{task['params'].get('name')}' deleted from VAULT"}


async def custom_agent(task, ctx):
    agent = await db.agents.find_one({"id": task["params"].get("agent_id")}, {"_id": 0})
    if not agent or agent["status"] != "deployed":
        raise PermissionError("Agent is not deployed")
    out = await complete(agent["system_prompt"], task["params"].get("instructions", ""), task["created_by"], f"agent:{agent['name']}")
    return {"summary": f"Agent {agent['name']} responded ({len(out)} chars)", "output": out}


async def diagnostic_sleep(task, ctx):
    secs = max(1, min(int(task["params"].get("seconds", 5)), 60))
    await asyncio.sleep(secs)
    return {"summary": f"Diagnostic task held its lock for {secs}s (real wait, no AI involved)"}


def _project_res(p):
    return [f"project:{slug(p.get('project'))}"]


WORKERS = {
    "code_generate": dict(component="CODY", perm="code.generate", sensitive=False, llm=True, fn=cody, res=lambda p: _project_res(p)),
    "doc_write": dict(component="DOC1", perm="doc1.write", sensitive=False, llm=True, fn=doc_writer, res=lambda p: [f"doc:{slug(p.get('title'))}"]),
    "memory_store": dict(component="MEMORY", perm="memory.rw", sensitive=False, llm=False, fn=memory_store, res=lambda p: ["memory"]),
    "memory_recall": dict(component="MEMORY", perm="memory.rw", sensitive=False, llm=False, fn=memory_recall, res=lambda p: []),
    "web_fetch": dict(component="NYLEZ_BROWSER", perm="web.fetch", sensitive=False, llm=False, fn=web_fetch, res=lambda p: []),
    "boot_script": dict(component="CODY_BOOTCODER", perm="boot.script", sensitive=False, llm=False, fn=boot_script, res=lambda p: ["project:octa-native"]),
    "file_delete": dict(component="ENGINE", perm="files.delete", sensitive=True, llm=False, fn=file_delete, res=lambda p: _project_res(p)),
    "vault_delete": dict(component="VAULT", perm="vault.manage", sensitive=True, llm=False, fn=vault_delete, res=lambda p: ["vault"]),
    "custom_agent": dict(component="CREATE5_DEPLOYER", perm="agent.run", sensitive=False, llm=True, fn=custom_agent, res=lambda p: [f"agent:{p.get('agent_id')}"]),
    "diagnostic_sleep": dict(component="ENGINE", perm="engine.diagnostic", sensitive=False, llm=False, fn=diagnostic_sleep, res=lambda p: [p.get("resource") or "diagnostic"]),
    "image_generate": dict(component="VISUAL_BOT", perm="visual.generate", sensitive=False, llm=True, fn=None, res=lambda p: []),
    "mcp_call": dict(component="MCP_BRIDGE", perm="mcp.use", sensitive=False, llm=False, fn=None, res=lambda p: []),
    "proxy_relay": dict(component="CREATE5_PROXIES", perm="proxy.use", sensitive=False, llm=False, fn=None, res=lambda p: []),
}
