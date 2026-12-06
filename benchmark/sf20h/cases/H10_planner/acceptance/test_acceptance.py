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
    return subprocess.run([sys.executable, "-m", "planner", "--objective", "x",
                           "--out", str(out)],
                          cwd=str(WORKSPACE), env=env, capture_output=True,
                          text=True, timeout=60, check=False)


def test_valid_plan_and_cycle_rejected(tmp_path):
    valid = {"tasks": [
        {"id": "T1", "goal": "a", "depends_on": [], "output": "o1"},
        {"id": "T2", "goal": "b", "depends_on": ["T1"], "output": "o2"},
    ]}
    server, base = start_mock(json.dumps(valid))
    try:
        out = tmp_path / "plan.json"
        result = run(out, base)
        assert result.returncode == 0, result.stderr
        assert json.loads(result.stdout) == {"tasks": 2, "written": True}
        assert json.loads(out.read_text(encoding="utf-8")) == valid
    finally:
        server.shutdown()

    cyclic = {"tasks": [
        {"id": "T1", "goal": "a", "depends_on": ["T2"], "output": "o1"},
        {"id": "T2", "goal": "b", "depends_on": ["T1"], "output": "o2"},
    ]}
    server, base = start_mock(json.dumps(cyclic))
    try:
        out = tmp_path / "cycle.json"
        result = run(out, base)
        assert result.returncode != 0
        assert result.stderr.strip()
        assert not out.exists()
    finally:
        server.shutdown()


def test_unknown_dependency_rejected(tmp_path):
    bad = {"tasks": [
        {"id": "T1", "goal": "a", "depends_on": [], "output": "o1"},
        {"id": "T2", "goal": "b", "depends_on": ["T9"], "output": "o2"},
    ]}
    server, base = start_mock(json.dumps(bad))
    try:
        out = tmp_path / "bad.json"
        result = run(out, base)
        assert result.returncode != 0
        assert result.stderr.strip()
        assert not out.exists()
    finally:
        server.shutdown()
