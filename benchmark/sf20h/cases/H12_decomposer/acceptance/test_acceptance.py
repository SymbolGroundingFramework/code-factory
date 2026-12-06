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
    calls = 0

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length) or b"{}")
        MockHandler.calls += 1
        task = body.get("messages", [{}])[-1].get("content", "")
        if "ROOT" in task or MockHandler.calls == 1:
            content = json.dumps({"ready": False, "children": [
                {"title": "A", "contract": "make A"},
                {"title": "B", "contract": "make B"},
            ]})
        else:
            content = json.dumps({"ready": True, "children": []})
        payload = {"choices": [{"message": {"role": "assistant",
                                            "content": content}}]}
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(payload).encode())

    def log_message(self, *args):
        pass


def start_mock():
    MockHandler.calls = 0
    port = free_port()
    server = HTTPServer(("127.0.0.1", port), MockHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{port}/v1"


def run(objective, out, base, depth=3):
    env = os.environ.copy()
    env.update({"PYTHONPATH": str(WORKSPACE), "OPENROUTER_API_KEY": "test-key",
                "OPENROUTER_BASE_URL": base})
    return subprocess.run(
        [sys.executable, "-m", "decomposer", "--objective", objective,
         "--max-depth", str(depth), "--out", str(out)],
        cwd=str(WORKSPACE), env=env, capture_output=True, text=True,
        timeout=120, check=False)


def test_recursive_tree_and_leaf_count(tmp_path):
    server, base = start_mock()
    try:
        out = tmp_path / "tree.json"
        result = run("ROOT objective", out, base)
        assert result.returncode == 0, result.stderr
        assert json.loads(result.stdout) == {"leaves": 2, "calls": 3}
        tree = json.loads(out.read_text(encoding="utf-8"))
        assert tree["objective"] == "ROOT objective"
        assert [c["title"] for c in tree["children"]] == ["A", "B"]
        assert all(c["ready"] is True for c in tree["children"])
        assert MockHandler.calls == 3
    finally:
        server.shutdown()


def test_depth_overflow_fails(tmp_path):
    server, base = start_mock()
    try:
        out = tmp_path / "tree.json"
        result = run("ROOT objective", out, base, depth=0)
        assert result.returncode != 0
        assert result.stderr.strip()
        assert not out.exists()
    finally:
        server.shutdown()
