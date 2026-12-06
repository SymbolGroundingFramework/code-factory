import json
import os
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])
MODEL = "deepseek/deepseek-v4.1-flash-1017"


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class MockHandler(BaseHTTPRequestHandler):
    requests = []

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length) or b"{}")
        MockHandler.requests.append({"path": self.path, "body": body,
                                     "auth": self.headers.get("Authorization")})
        content = "MOCK: " + body.get("messages", [{}])[-1].get("content", "")
        payload = {"choices": [{"message": {"role": "assistant",
                                            "content": content}}]}
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(payload).encode())

    def log_message(self, *args):
        pass


def mock_server():
    port = free_port()
    server = HTTPServer(("127.0.0.1", port), MockHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, f"http://127.0.0.1:{port}/v1"


def run(args, env_extra):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(WORKSPACE)
    env.update(env_extra)
    return subprocess.run([sys.executable, "-m", "llmcli", *args],
                          cwd=str(WORKSPACE), env=env, capture_output=True,
                          text=True, timeout=60, check=False)


def test_single_turn_request_shape_and_output():
    server, base = mock_server()
    try:
        MockHandler.requests.clear()
        result = run(["--prompt", "hello"], {
            "OPENROUTER_API_KEY": "test-key",
            "OPENROUTER_BASE_URL": base,
        })
        assert result.returncode == 0, result.stderr
        assert result.stdout == "MOCK: hello\n"
        assert len(MockHandler.requests) == 1
        request = MockHandler.requests[0]
        assert request["path"].endswith("/chat/completions")
        assert request["body"]["model"] == MODEL
        assert request["body"]["messages"] == [{"role": "user", "content": "hello"}]
        assert request["auth"] == "Bearer test-key"
    finally:
        server.shutdown()


def test_missing_key_and_api_failure():
    server, base = mock_server()
    try:
        missing = run(["--prompt", "x"], {"OPENROUTER_BASE_URL": base,
                                          "OPENROUTER_API_KEY": ""})
        assert missing.returncode != 0
        assert missing.stderr.strip()
        assert missing.stdout.strip() == ""

        dead = free_port()
        failed = run(["--prompt", "x"], {
            "OPENROUTER_API_KEY": "test-key",
            "OPENROUTER_BASE_URL": f"http://127.0.0.1:{dead}/v1",
        })
        assert failed.returncode != 0
        assert failed.stderr.strip()
        assert failed.stdout.strip() == ""
    finally:
        server.shutdown()
