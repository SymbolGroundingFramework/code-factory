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


def start():
    port = free_port()
    env = os.environ.copy()
    env["PYTHONPATH"] = str(WORKSPACE)
    proc = subprocess.Popen([sys.executable, "-m", "strictapi", "--port", str(port)],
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


def call(port, method, path, body=None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=data,
                                 method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            raw = response.read()
            return response.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        return exc.code, (json.loads(raw) if raw else None)


def test_exact_success_contract():
    proc, port = start()
    try:
        status, order = call(port, "POST", "/orders", {
            "customer_id": "c1",
            "items": [{"sku": "a", "qty": 2}, {"sku": "b", "qty": 1}],
            "note": None,
        })
        assert status == 201
        assert order == {"order_id": 1, "customer_id": "c1",
                         "items": [{"sku": "a", "qty": 2},
                                   {"sku": "b", "qty": 1}],
                         "total_items": 3, "note": None}
        status, fetched = call(port, "GET", "/orders/1")
        assert status == 200 and fetched == order
    finally:
        proc.terminate()
        proc.wait(timeout=5)


def test_extra_fields_and_types_rejected():
    proc, port = start()
    try:
        bad = [
            {"customer_id": "c1", "items": [], "note": None},
            {"customer_id": "c1", "items": [{"sku": "a", "qty": 0}]},
            {"customer_id": "c1", "items": [{"sku": "a", "qty": True}]},
            {"customer_id": "c1", "items": [{"sku": "a", "qty": 1, "x": 2}]},
            {"customer_id": "c1", "items": [{"sku": "a", "qty": 1}], "extra": 1},
            {"items": [{"sku": "a", "qty": 1}]},
        ]
        for body in bad:
            status, error = call(port, "POST", "/orders", body)
            assert status == 400, body
            assert error["error"]["code"] == "invalid_request"
        status, error = call(port, "GET", "/nope")
        assert status == 404 and error["error"]["code"] == "not_found"
    finally:
        proc.terminate()
        proc.wait(timeout=5)
