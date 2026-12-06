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
        prompt = body.get("messages", [{}])[-1].get("content", "")
        payload = {"choices": [{"message": {"role": "assistant",
                                            "content": "MOCK: " + prompt}}]}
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


def run(stdin_text, base):
    env = os.environ.copy()
    env.update({"PYTHONPATH": str(WORKSPACE), "OPENROUTER_API_KEY": "test-key",
                "OPENROUTER_BASE_URL": base})
    return subprocess.run([sys.executable, "-m", "chatcli"],
                          cwd=str(WORKSPACE), env=env, input=stdin_text,
                          capture_output=True, text=True, timeout=60, check=False)


def test_two_turns_blank_ignored_and_exit():
    server, base = start_mock()
    try:
        MockHandler.requests.clear()
        result = run("hello\n\n  \nagain\n/exit\n", base)
        assert result.returncode == 0, result.stderr
        assert result.stdout == "assistant: MOCK: hello\nassistant: MOCK: again\n"
        assert len(MockHandler.requests) == 2
        assert MockHandler.requests[0]["messages"] == [
            {"role": "user", "content": "hello"}]
    finally:
        server.shutdown()


def test_eof_exits_cleanly_and_missing_key_fails():
    server, base = start_mock()
    try:
        eof = run("one\n", base)
        assert eof.returncode == 0, eof.stderr
        env = os.environ.copy()
        env.update({"PYTHONPATH": str(WORKSPACE), "OPENROUTER_API_KEY": "",
                    "OPENROUTER_BASE_URL": base})
        missing = subprocess.run([sys.executable, "-m", "chatcli"],
                                 cwd=str(WORKSPACE), env=env, input="",
                                 capture_output=True, text=True, timeout=60,
                                 check=False)
        assert missing.returncode != 0
        assert missing.stderr.strip()
        assert missing.stdout.strip() == ""
    finally:
        server.shutdown()
