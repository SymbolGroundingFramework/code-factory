import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def request(port, method, path, body=None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}{path}", data=data, method=method,
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=5) as response:
            raw = response.read()
            return response.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        return exc.code, (json.loads(raw) if raw else None)


def start_server():
    port = free_port()
    env = os.environ.copy()
    env["PYTHONPATH"] = str(WORKSPACE)
    process = subprocess.Popen(
        [sys.executable, "-m", "tasksapi", "--port", str(port)],
        cwd=str(WORKSPACE), env=env,
        stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    for _ in range(60):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                return process, port
        except OSError:
            if process.poll() is not None:
                raise AssertionError(process.stderr.read().decode())
            time.sleep(0.1)
    process.terminate()
    raise AssertionError("server did not start")


def test_task_lifecycle():
    process, port = start_server()
    try:
        status, data = request(port, "GET", "/tasks")
        assert status == 200 and data == []
        status, created = request(port, "POST", "/tasks", {"title": "write"})
        assert status == 201 and created["id"] == 1
        assert created["title"] == "write" and created["done"] is False
        status, fetched = request(port, "GET", "/tasks/1")
        assert status == 200 and fetched == created
        status, updated = request(port, "PATCH", "/tasks/1", {"done": True})
        assert status == 200 and updated["done"] is True
        status, _ = request(port, "DELETE", "/tasks/1")
        assert status == 204
        status, _ = request(port, "GET", "/tasks/1")
        assert status == 404
    finally:
        process.terminate()
        process.wait(timeout=5)


def test_invalid_requests():
    process, port = start_server()
    try:
        status, error = request(port, "POST", "/tasks", {"title": "  "})
        assert status == 400 and "error" in error
        status, error = request(port, "GET", "/nope")
        assert status == 404 and "error" in error
    finally:
        process.terminate()
        process.wait(timeout=5)
