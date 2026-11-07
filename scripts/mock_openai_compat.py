#!/usr/bin/env python3
"""Deterministic OpenAI-compatible mock endpoint (POST /v1/chat/completions) used ONLY to verify the adapter protocol and
the MARIN → ORCHESTRA → CODY → DOC1 chain offline. It is not an AI model. Usage: python3 scripts/mock_openai_compat.py 9100"""
import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

CODE = {"summary": "Mock CODY: calc module with tests", "files": [
    {"path": "calc.py", "content": "def add(a, b):\n    return a + b\n\n\ndef mul(a, b):\n    return a * b\n"},
    {"path": "test_calc.py", "content": "from calc import add, mul\n\n\ndef test_add():\n    assert add(2, 3) == 5\n\n\ndef test_mul():\n    assert mul(4, 5) == 20\n"}]}
MARIN = {"reply": "Mock MARIN: creating a CODY task.", "task": {"type": "code_generate", "title": "Mock calc module", "params": {"project": "mock-calc", "instructions": "calc"}}}


class H(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        system = body["messages"][0]["content"]
        content = json.dumps(MARIN if "You are MARIN" in system else CODE if "You are CODY" in system else {"reply": "ok", "task": None})
        out = json.dumps({"id": "mock", "object": "chat.completion", "model": body.get("model"),
                          "choices": [{"index": 0, "message": {"role": "assistant", "content": content}, "finish_reason": "stop"}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    HTTPServer(("127.0.0.1", int(sys.argv[1] if len(sys.argv) > 1 else 9100)), H).serve_forever()
