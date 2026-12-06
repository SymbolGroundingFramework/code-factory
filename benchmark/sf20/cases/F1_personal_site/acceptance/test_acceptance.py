import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])
CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")


def run(*args):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(WORKSPACE)
    return subprocess.run([sys.executable, "-m", "sitebuilder", *args],
                          cwd=str(WORKSPACE), env=env, capture_output=True,
                          text=True, timeout=60, check=False)


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def serve(directory):
    port = free_port()
    proc = subprocess.Popen(
        [sys.executable, "-m", "http.server", str(port), "--directory", str(directory)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(60):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                return proc, port
        except OSError:
            time.sleep(0.05)
    proc.terminate()
    raise AssertionError("server did not start")


def test_generated_files_and_contract(tmp_path):
    out = tmp_path / "site"
    result = run("--out", str(out))
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["generated"] is True
    html = (out / "index.html").read_text(encoding="utf-8")
    css = (out / "styles.css").read_text(encoding="utf-8")
    assert "Ada Example" in html
    for section in ("about", "projects", "contact"):
        assert f'id="{section}"' in html
        assert f'href="#{section}"' in html
    assert html.lower().count("viewport") >= 1
    assert "@media" in css and "max-width" in css
    assert "mailto:" in html
    assert "http://" not in css and "https://" not in css


def test_rendered_page_in_chrome(tmp_path):
    out = tmp_path / "site"
    assert run("--out", str(out)).returncode == 0
    proc, port = serve(out)
    try:
        url = f"http://127.0.0.1:{port}/"
        rendered = subprocess.run(
            [str(CHROME), "--headless=new", "--disable-gpu", "--dump-dom", url],
            capture_output=True, text=True, timeout=60, check=False)
        assert rendered.returncode == 0, rendered.stderr
        dom = rendered.stdout
        assert "Ada Example" in dom and 'id="projects"' in dom

        shot = tmp_path / "shot.png"
        subprocess.run(
            [str(CHROME), "--headless=new", "--disable-gpu",
             "--window-size=390,844", f"--screenshot={shot}", url],
            capture_output=True, text=True, timeout=60, check=False)
        assert shot.exists() and shot.stat().st_size > 3000
    finally:
        proc.terminate()
        proc.wait(timeout=5)


def test_invalid_output_fails(tmp_path):
    blocker = tmp_path / "blocker"
    blocker.write_text("file", encoding="utf-8")
    result = run("--out", str(blocker / "site"))
    assert result.returncode != 0
    assert result.stderr.strip()
    assert result.stdout.strip() == ""
