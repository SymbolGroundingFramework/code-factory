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
    responses = []
    calls = 0
    requests = []

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length) or b"{}")
        MockHandler.requests.append(body)
        index = MockHandler.calls
        MockHandler.calls += 1
        status, content = MockHandler.responses[min(index,
                                                   len(MockHandler.responses) - 1)]
        if status >= 500 and index == 1 and len(MockHandler.responses) > 2:
            # first attempt at step 2 fails, retry sees the next response
            pass
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        if content is not None:
            payload = {"choices": [{"message": {"role": "assistant",
                                                "content": content}}]}
            self.wfile.write(json.dumps(payload).encode())

    def log_message(self, *args):
        pass


def start_mock(responses):
    MockHandler.responses = responses
    MockHandler.calls = 0
    MockHandler.requests = []
    port = free_port()
    server = HTTPServer(("127.0.0.1", port), MockHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{port}/v1"


def run(out, base, steps=3):
    env = os.environ.copy()
    env.update({"PYTHONPATH": str(WORKSPACE), "OPENROUTER_API_KEY": "test-key",
                "OPENROUTER_BASE_URL": base})
    return subprocess.run(
        [sys.executable, "-m", "flowllm", "--objective", "build",
         "--steps", str(steps), "--out", str(out)],
        cwd=str(WORKSPACE), env=env, capture_output=True, text=True,
        timeout=90, check=False)


def test_sequential_calls_and_final_artifact(tmp_path):
    server, base = start_mock([(200, "S1"), (200, "S2"), (200, "S3")])
    try:
        out = tmp_path / "final.txt"
        result = run(out, base, 3)
        assert result.returncode == 0, result.stderr
        assert json.loads(result.stdout) == {"steps": 3, "calls": 3}
        assert out.read_text(encoding="utf-8") == "S3"
        assert len(MockHandler.requests) == 3
        first = MockHandler.requests[0]["messages"][0]["content"]
        assert "build" in first
        second = MockHandler.requests[1]["messages"][0]["content"]
        assert "S1" in second and "2" in second
        third = MockHandler.requests[2]["messages"][0]["content"]
        assert "S2" in third
    finally:
        server.shutdown()


def test_transient_retry_and_permanent_failure(tmp_path):
    server, base = start_mock([(200, "OK1"), (500, None), (200, "OK2")])
    try:
        out = tmp_path / "retry.txt"
        result = run(out, base, 2)
        assert result.returncode == 0, result.stderr
        assert out.read_text(encoding="utf-8") == "OK2"
        assert len(MockHandler.requests) == 3
    finally:
        server.shutdown()

    server, base = start_mock([(200, "A"), (400, None)])
    try:
        out = tmp_path / "bad.txt"
        result = run(out, base, 2)
        assert result.returncode != 0
        assert result.stderr.strip()
        assert not out.exists()
    finally:
        server.shutdown()


def test_invalid_steps(tmp_path):
    server, base = start_mock([(200, "X")])
    try:
        result = run(tmp_path / "x.txt", base, 0)
        assert result.returncode != 0
        assert result.stderr.strip()
        assert not (tmp_path / "x.txt").exists()
    finally:
        server.shutdown()
