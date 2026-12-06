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
    requests = []

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length) or b"{}")
        MockHandler.requests.append(body)
        payload = {"choices": [{"message": {"role": "assistant",
                                            "content": "EXPLAINED"}}]}
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(payload).encode())

    def log_message(self, *args):
        pass


def start_mock():
    port = free_port()
    server = HTTPServer(("127.0.0.1", port), MockHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{port}/v1"


def run(args, base):
    env = os.environ.copy()
    env.update({"PYTHONPATH": str(WORKSPACE), "OPENROUTER_API_KEY": "test-key",
                "OPENROUTER_BASE_URL": base})
    return subprocess.run([sys.executable, "-m", "codeqa", *args],
                          cwd=str(WORKSPACE), env=env, capture_output=True,
                          text=True, timeout=60, check=False)


def test_all_files_once_in_order(tmp_path):
    first = tmp_path / "one.py"
    second = tmp_path / "two.py"
    first.write_text("FIRST_UNIQUE = 1\n", encoding="utf-8")
    second.write_text("SECOND_UNIQUE = 2\n", encoding="utf-8")
    server, base = start_mock()
    try:
        MockHandler.requests.clear()
        result = run(["--files", str(first), str(second),
                      "--question", "What do these do?"], base)
        assert result.returncode == 0, result.stderr
        assert result.stdout == "EXPLAINED\n"
        assert len(MockHandler.requests) == 1
        messages = MockHandler.requests[0]["messages"]
        assert len(messages) == 1 and messages[0]["role"] == "user"
        content = messages[0]["content"]
        assert "What do these do?" in content
        assert content.count("FIRST_UNIQUE = 1") == 1
        assert content.count("SECOND_UNIQUE = 2") == 1
        assert str(first) in content and str(second) in content
        assert content.index(str(first)) < content.index(str(second))
    finally:
        server.shutdown()


def test_missing_file_fails_before_request(tmp_path):
    present = tmp_path / "present.py"
    present.write_text("X = 1\n", encoding="utf-8")
    server, base = start_mock()
    try:
        MockHandler.requests.clear()
        result = run(["--files", str(present), str(tmp_path / "missing.py"),
                      "--question", "q"], base)
        assert result.returncode != 0
        assert result.stderr.strip()
        assert result.stdout.strip() == ""
        assert MockHandler.requests == []
    finally:
        server.shutdown()
