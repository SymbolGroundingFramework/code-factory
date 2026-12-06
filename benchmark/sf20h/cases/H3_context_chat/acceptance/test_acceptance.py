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
                                            "content": "R:" + prompt}}]}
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


def run(stdin_text, base, extra=()):
    env = os.environ.copy()
    env.update({"PYTHONPATH": str(WORKSPACE), "OPENROUTER_API_KEY": "test-key",
                "OPENROUTER_BASE_URL": base})
    return subprocess.run([sys.executable, "-m", "chatctx", *extra],
                          cwd=str(WORKSPACE), env=env, input=stdin_text,
                          capture_output=True, text=True, timeout=60, check=False)


def test_history_roles_and_order():
    server, base = start_mock()
    try:
        MockHandler.requests.clear()
        result = run("one\ntwo\n/exit\n", base)
        assert result.returncode == 0, result.stderr
        assert result.stdout == "assistant: R:one\nassistant: R:two\n"
        assert len(MockHandler.requests) == 2
        first = MockHandler.requests[0]["messages"]
        second = MockHandler.requests[1]["messages"]
        assert first == [{"role": "user", "content": "one"}]
        assert second == [
            {"role": "user", "content": "one"},
            {"role": "assistant", "content": "R:one"},
            {"role": "user", "content": "two"},
        ]
    finally:
        server.shutdown()


def test_system_prompt_preserved():
    server, base = start_mock()
    try:
        MockHandler.requests.clear()
        result = run("hi\nbye\n/exit\n", base, ("--system", "be terse"))
        assert result.returncode == 0, result.stderr
        for request in MockHandler.requests:
            messages = request["messages"]
            assert messages[0] == {"role": "system", "content": "be terse"}
        assert MockHandler.requests[1]["messages"][-1] == {
            "role": "user", "content": "bye"}
    finally:
        server.shutdown()


def test_missing_key_fails_before_network():
    env = os.environ.copy()
    env.update({"PYTHONPATH": str(WORKSPACE),
                "OPENROUTER_BASE_URL": "http://127.0.0.1:1/v1",
                "OPENROUTER_API_KEY": ""})
    result = subprocess.run([sys.executable, "-m", "chatctx"],
                            cwd=str(WORKSPACE), env=env, input="hi\n",
                            capture_output=True, text=True, timeout=30,
                            check=False)
    assert result.returncode != 0
    assert "OPENROUTER_API_KEY" in result.stderr
    assert result.stdout.strip() == ""
