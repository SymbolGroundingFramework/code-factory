import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])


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


def test_add_task_through_ui():
    proc, port = start()
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 900, "height": 700})
            page.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle")
            page.fill("#title", "Buy milk")
            page.click("#add")
            page.wait_for_function(
                "document.querySelector('#tasks') && "
                "document.querySelector('#tasks').innerText.includes('Buy milk')",
                timeout=5000)
            assert page.locator("#tasks li").count() >= 1
            page.screenshot(path=str(Path(os.environ["FACTORY_OUT"]) / "f2_ui.png"))
            browser.close()
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/tasks",
                                    timeout=10) as response:
            tasks = json.loads(response.read())
        assert tasks[0]["title"] == "Buy milk"
    finally:
        proc.terminate()
        proc.wait(timeout=5)
