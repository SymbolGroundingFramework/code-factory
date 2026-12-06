import json
import os
import socket
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class MockHandler(BaseHTTPRequestHandler):
    content = ""

    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length", 0)))
        payload = {"choices": [{"message": {"role": "assistant",
                                            "content": MockHandler.content}}]}
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(payload).encode())

    def log_message(self, *args):
        pass


def start_mock(content):
    MockHandler.content = content
    port = free_port()
    server = HTTPServer(("127.0.0.1", port), MockHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{port}/v1"


def run(out, base):
    env = os.environ.copy()
    env.update({"PYTHONPATH": str(WORKSPACE), "OPENROUTER_API_KEY": "test-key",
                "OPENROUTER_BASE_URL": base})
    return subprocess.run([sys.executable, "-m", "jsongen", "--request", "x",
                           "--out", str(out)],
                          cwd=str(WORKSPACE), env=env, capture_output=True,
                          text=True, timeout=60, check=False)


def test_bare_and_fenced_valid(tmp_path):
    payload = {"title": "T", "tags": ["a", "b"], "score": 80}
    for content in (json.dumps(payload),
                    "```json\n" + json.dumps(payload) + "\n```"):
        server, base = start_mock(content)
        try:
            out = tmp_path / "out.json"
            result = run(out, base)
            assert result.returncode == 0, result.stderr
            assert json.loads(out.read_text(encoding="utf-8")) == payload
            assert json.loads(result.stdout) == {"written": True, "fields": 3}
        finally:
            server.shutdown()


def test_invalid_responses_do_not_write(tmp_path):
    cases = [
        "not json",
        json.dumps({"title": "T", "tags": ["a"]}),
        json.dumps({"title": "T", "tags": ["a"], "score": 101}),
        json.dumps({"title": "T", "tags": [1], "score": 50}),
        json.dumps({"title": "T", "tags": [], "score": "50"}),
        json.dumps({"title": "T", "tags": [], "score": 50, "extra": 1}),
    ]
    for content in cases:
        server, base = start_mock(content)
        try:
            out = tmp_path / "out.json"
            if out.exists():
                out.unlink()
            result = run(out, base)
            assert result.returncode != 0, content
            assert result.stderr.strip()
            assert not out.exists(), content
        finally:
            server.shutdown()
