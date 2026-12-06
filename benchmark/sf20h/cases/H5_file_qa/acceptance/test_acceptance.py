import json
import os
import socket
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])
FILE_TEXT = "Alpha line\nBeta line with café\n"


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
                                            "content": "ANSWER"}}]}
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


def run(path, question, base):
    env = os.environ.copy()
    env.update({"PYTHONPATH": str(WORKSPACE), "OPENROUTER_API_KEY": "test-key",
                "OPENROUTER_BASE_URL": base})
    return subprocess.run(
        [sys.executable, "-m", "fileqa", "--file", str(path),
         "--question", question],
        cwd=str(WORKSPACE), env=env, capture_output=True, text=True,
        timeout=60, check=False)


def test_file_and_question_included_once(tmp_path):
    source = tmp_path / "doc.md"
    source.write_text(FILE_TEXT, encoding="utf-8")
    server, base = start_mock()
    try:
        MockHandler.requests.clear()
        result = run(source, "What is this?", base)
        assert result.returncode == 0, result.stderr
        assert result.stdout == "ANSWER\n"
        assert len(MockHandler.requests) == 1
        messages = MockHandler.requests[0]["messages"]
        assert len(messages) == 1 and messages[0]["role"] == "user"
        content = messages[0]["content"]
        assert "What is this?" in content
        assert FILE_TEXT in content
        assert content.count(FILE_TEXT) == 1
    finally:
        server.shutdown()


def test_missing_file_and_missing_key_fail(tmp_path):
    server, base = start_mock()
    try:
        MockHandler.requests.clear()
        missing = run(tmp_path / "nope.md", "q", base)
        assert missing.returncode != 0
        assert missing.stderr.strip()
        assert missing.stdout.strip() == ""
        assert MockHandler.requests == []

        env = os.environ.copy()
        env.update({"PYTHONPATH": str(WORKSPACE), "OPENROUTER_API_KEY": "",
                    "OPENROUTER_BASE_URL": base})
        existing = tmp_path / "exists.md"
        existing.write_text("content", encoding="utf-8")
        no_key = subprocess.run(
            [sys.executable, "-m", "fileqa", "--file", str(existing),
             "--question", "q"],
            cwd=str(WORKSPACE), env=env, capture_output=True, text=True,
            timeout=30, check=False)
        assert no_key.returncode != 0
        assert "OPENROUTER_API_KEY" in no_key.stderr
    finally:
        server.shutdown()
