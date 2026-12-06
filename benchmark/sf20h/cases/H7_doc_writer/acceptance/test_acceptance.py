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
        length = int(self.headers.get("Content-Length", 0))
        self.rfile.read(length)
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


def run(topic, out, base):
    env = os.environ.copy()
    env.update({"PYTHONPATH": str(WORKSPACE), "OPENROUTER_API_KEY": "test-key",
                "OPENROUTER_BASE_URL": base})
    return subprocess.run([sys.executable, "-m", "docwriter", "--topic", topic,
                           "--out", str(out)],
                          cwd=str(WORKSPACE), env=env, capture_output=True,
                          text=True, timeout=60, check=False)


def test_answer_extracted_and_comments_discarded(tmp_path):
    server, base = start_mock(
        "<answer>Essay body\nsecond line</answer><comments>ignore me</comments>")
    try:
        out = tmp_path / "essay.txt"
        result = run("topic", out, base)
        assert result.returncode == 0, result.stderr
        assert out.read_text(encoding="utf-8") == "Essay body\nsecond line"
        assert json.loads(result.stdout) == {"written": True, "chars": 22}
    finally:
        server.shutdown()


def test_untagged_content_is_written(tmp_path):
    server, base = start_mock("plain answer")
    try:
        out = tmp_path / "essay.txt"
        result = run("topic", out, base)
        assert result.returncode == 0, result.stderr
        assert out.read_text(encoding="utf-8") == "plain answer"
    finally:
        server.shutdown()


def test_malformed_answer_fails_without_file(tmp_path):
    server, base = start_mock("<answer>unclosed")
    try:
        out = tmp_path / "essay.txt"
        result = run("topic", out, base)
        assert result.returncode != 0
        assert result.stderr.strip()
        assert not out.exists()
    finally:
        server.shutdown()
