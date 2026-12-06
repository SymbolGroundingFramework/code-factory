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
        reply = "R:" + prompt[:10]
        payload = {"choices": [{"message": {"role": "assistant",
                                            "content": reply}}]}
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


def run(stdin_text, base, extra):
    env = os.environ.copy()
    env.update({"PYTHONPATH": str(WORKSPACE), "OPENROUTER_API_KEY": "test-key",
                "OPENROUTER_BASE_URL": base})
    return subprocess.run([sys.executable, "-m", "chatctx2", *extra],
                          cwd=str(WORKSPACE), env=env, input=stdin_text,
                          capture_output=True, text=True, timeout=60, check=False)


def total_chars(messages):
    return sum(len(m.get("content", "")) for m in messages)


def test_budget_system_and_latest_preserved():
    server, base = start_mock()
    try:
        MockHandler.requests.clear()
        first = "a" * 20
        second = "b" * 20
        result = run(f"{first}\n{second}\n/exit\n", base,
                     ("--system", "system", "--max-chars", "50"))
        assert result.returncode == 0, result.stderr
        assert len(MockHandler.requests) == 2
        one = MockHandler.requests[0]["messages"]
        two = MockHandler.requests[1]["messages"]
        assert total_chars(one) <= 50
        assert total_chars(two) <= 50
        assert one[0] == {"role": "system", "content": "system"}
        assert two[0] == {"role": "system", "content": "system"}
        assert one[-1] == {"role": "user", "content": first}
        assert two[-1] == {"role": "user", "content": second}
        assert all(m["role"] != "system" or i == 0 for i, m in enumerate(two))
        assert [m["role"] for m in two] == ["system", "user"]
    finally:
        server.shutdown()


def test_unbounded_history_when_budget_is_large():
    server, base = start_mock()
    try:
        MockHandler.requests.clear()
        result = run("one\ntwo\n/exit\n", base, ("--max-chars", "5000"))
        assert result.returncode == 0, result.stderr
        second = MockHandler.requests[1]["messages"]
        assert [m["role"] for m in second] == ["user", "assistant", "user"]
        assert second[0]["content"] == "one"
        assert second[-1]["content"] == "two"
    finally:
        server.shutdown()
