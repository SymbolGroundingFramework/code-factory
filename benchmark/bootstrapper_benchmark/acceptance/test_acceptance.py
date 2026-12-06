import json
import os
import socket
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

WORKSPACE = Path(os.environ["BOOTSTRAP_WORKSPACE"])
MODEL = "deepseek/deepseek-v4.1-flash-1017"


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class MockHandler(BaseHTTPRequestHandler):
    content = ""
    requests = []

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length) or b"{}")
        MockHandler.requests.append({"path": self.path, "body": body})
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
    MockHandler.requests.clear()
    port = free_port()
    server = HTTPServer(("127.0.0.1", port), MockHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{port}/v1"


def run(spec_text, out, base, extra=()):
    spec = out.parent / "spec.md"
    spec.parent.mkdir(parents=True, exist_ok=True)
    spec.write_text(spec_text, encoding="utf-8")
    env = os.environ.copy()
    env.update({"PYTHONPATH": str(WORKSPACE), "OPENROUTER_API_KEY": "test-key",
                "OPENROUTER_BASE_URL": base})
    return subprocess.run(
        [sys.executable, "-m", "miniboot", "build", "--spec", str(spec),
         "--out", str(out), *extra],
        cwd=str(WORKSPACE), env=env, capture_output=True, text=True,
        timeout=60, check=False)


def test_one_call_and_files(tmp_path):
    response = json.dumps({"files": [
        {"path": "a.py", "content": "A = 1\n"},
        {"path": "b.py", "content": "B = 2\n"}]})
    server, base = start_mock(response)
    try:
        out = tmp_path / "out"
        result = run("Build two modules.", out, base)
        assert result.returncode == 0, result.stderr
        assert json.loads(result.stdout) == {"status": "built",
                                             "files": ["a.py", "b.py"]}
        assert (out / "a.py").read_text(encoding="utf-8") == "A = 1\n"
        assert (out / "b.py").read_text(encoding="utf-8") == "B = 2\n"
        assert len(MockHandler.requests) == 1
        body = MockHandler.requests[0]["body"]
        assert body["model"] == MODEL
        assert "Build two modules." in body["messages"][0]["content"]
    finally:
        server.shutdown()


def test_invalid_responses_write_nothing(tmp_path):
    cases = [
        "not json",
        json.dumps({"files": []}),
        json.dumps({"files": [{"path": "../escape.py", "content": "X"}]}),
        json.dumps({"files": [{"path": "a.txt", "content": "X"}]}),
        json.dumps({"files": [{"path": "a.py", "content": ""}]}),
        json.dumps({"files": [{"path": "a.py", "content": "A"},
                              {"path": "a.py", "content": "B"}]}),
        json.dumps({"files": [{"path": "a.py", "content": "A"}], "extra": 1}),
    ]
    for content in cases:
        server, base = start_mock(content)
        try:
            out = tmp_path / ("out_" + str(abs(hash(content))))
            result = run("spec", out, base)
            assert result.returncode != 0, content
            assert result.stderr.strip()
            assert not (out / "escape.py").exists()
            assert not (out / "a.py").exists()
            assert not (out / "a.txt").exists()
        finally:
            server.shutdown()


def test_missing_key_and_bad_max_files(tmp_path):
    env = os.environ.copy()
    env.update({"PYTHONPATH": str(WORKSPACE), "OPENROUTER_API_KEY": "",
                "OPENROUTER_BASE_URL": "http://127.0.0.1:1/v1"})
    spec = tmp_path / "spec.md"
    spec.write_text("x", encoding="utf-8")
    no_key = subprocess.run(
        [sys.executable, "-m", "miniboot", "build", "--spec", str(spec),
         "--out", str(tmp_path / "out")], cwd=str(WORKSPACE), env=env,
        capture_output=True, text=True, timeout=30, check=False)
    assert no_key.returncode != 0
    assert "OPENROUTER_API_KEY" in no_key.stderr

    server, base = start_mock(json.dumps({"files": [
        {"path": "a.py", "content": "A"}]}))
    try:
        bad = run("spec", tmp_path / "out2", base, ("--max-files", "0"))
        assert bad.returncode != 0
        assert bad.stderr.strip()
    finally:
        server.shutdown()


def test_optional_live_integration(tmp_path):
    if os.environ.get("MINIBOOT_LIVE") != "1":
        import pytest
        pytest.skip("live integration not enabled")
    env = os.environ.copy()
    env["PYTHONPATH"] = str(WORKSPACE)
    spec = tmp_path / "spec.md"
    spec.write_text("Create a module hello.py defining greet() returning 'hi'.",
                    encoding="utf-8")
    out = tmp_path / "out"
    result = subprocess.run(
        [sys.executable, "-m", "miniboot", "build", "--spec", str(spec),
         "--out", str(out)], cwd=str(WORKSPACE), env=env,
        capture_output=True, text=True, timeout=120, check=False)
    assert result.returncode == 0, result.stderr
    files = list(out.glob("*.py"))
    assert files
    import ast
    for path in files:
        ast.parse(path.read_text(encoding="utf-8"))
