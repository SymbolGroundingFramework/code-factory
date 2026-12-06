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
    proc = subprocess.Popen([sys.executable, "-m", "notesapp", "--port", str(port)],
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


def test_add_search_delete_through_ui():
    proc, port = start()
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 900, "height": 700})
            page.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle")

            page.fill("#title", "Alpha note")
            page.click("#add")
            page.wait_for_function(
                "document.querySelector('#notes').innerText.includes('Alpha note')")
            page.fill("#title", "Beta note")
            page.click("#add")
            page.wait_for_function(
                "document.querySelector('#notes').innerText.includes('Beta note')")

            page.fill("#search", "bet")
            page.wait_for_timeout(200)
            visible = page.locator("#notes li:visible").all_inner_texts()
            assert len(visible) == 1 and "Beta note" in visible[0]

            page.fill("#search", "")
            page.wait_for_timeout(200)
            page.locator("#notes li", has_text="Alpha note").locator(".delete").click()
            page.wait_for_function(
                "!document.querySelector('#notes').innerText.includes('Alpha note')")

            page.screenshot(path=str(Path(os.environ["FACTORY_OUT"]) / "f3_ui.png"))
            browser.close()

        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/notes", timeout=10) as response:
            notes = json.loads(response.read())
        assert [n["title"] for n in notes] == ["Beta note"]
    finally:
        proc.terminate()
        proc.wait(timeout=5)


def test_blank_note_rejected():
    proc, port = start()
    try:
        request = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/notes",
            data=json.dumps({"title": "  "}).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        try:
            urllib.request.urlopen(request, timeout=10)
            raise AssertionError("blank title was accepted")
        except urllib.error.HTTPError as exc:
            assert exc.code == 400
    finally:
        proc.terminate()
        proc.wait(timeout=5)
