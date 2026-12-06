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
CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def start():
    port = free_port()
    env = os.environ.copy()
    env["PYTHONPATH"] = str(WORKSPACE)
    proc = subprocess.Popen([sys.executable, "-m", "taskboard", "--port", str(port)],
                            cwd=str(WORKSPACE), env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    for _ in range(80):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                return proc, port
        except OSError:
            time.sleep(0.05)
    proc.terminate()
    raise AssertionError(proc.stderr.read().decode())


def request(port, method, path, body=None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}{path}", data=data, method=method,
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            raw = response.read()
            return response.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        return exc.code, (json.loads(raw) if raw else None)


def test_ui_and_api_integration():
    proc, port = start()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=10) as response:
            status = response.status
            page = response.read().decode()
        assert status == 200
        for marker in ('id="title"', 'id="add"', 'id="tasks"'):
            assert marker in page

        status, created = request(port, "POST", "/api/tasks", {"title": "Buy milk"})
        assert status == 201 and created["id"] == 1
        status, tasks = request(port, "GET", "/api/tasks")
        assert status == 200 and tasks == [{"id": 1, "title": "Buy milk", "done": False}]

        rendered = subprocess.run(
            [str(CHROME), "--headless=new", "--disable-gpu", "--virtual-time-budget=3000",
             "--dump-dom", f"http://127.0.0.1:{port}/"],
            capture_output=True, text=True, timeout=60, check=False)
        assert rendered.returncode == 0, rendered.stderr
        assert 'data-id="1"' in rendered.stdout
        assert "Buy milk" in rendered.stdout

        status, updated = request(port, "PATCH", "/api/tasks/1", {"done": True})
        assert status == 200 and updated["done"] is True
    finally:
        proc.terminate()
        proc.wait(timeout=5)


def test_invalid_requests():
    proc, port = start()
    try:
        status, error = request(port, "POST", "/api/tasks", {"title": "  "})
        assert status == 400 and "error" in error
        status, error = request(port, "GET", "/api/tasks/99")
        assert status == 404 and "error" in error
    finally:
        proc.terminate()
        proc.wait(timeout=5)
