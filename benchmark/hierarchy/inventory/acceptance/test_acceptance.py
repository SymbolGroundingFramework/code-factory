import json
import os
import subprocess
import sys
from pathlib import Path

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])
sys.path.insert(0, str(WORKSPACE))


def test_components_and_integration(tmp_path):
    from inventory.models import Item
    from inventory.store import ItemStore
    from inventory.service import InventoryService

    item = Item(sku="a", qty=2)
    assert item.sku == "a" and item.qty == 2

    store = ItemStore(str(tmp_path / "inv.db"))
    service = InventoryService(store)
    assert service.add(" a ", 2) == Item(sku="a", qty=2)
    service.add("b", 3)
    assert [i.sku for i in service.list()] == ["a", "b"]
    assert service.total() == 5

    for sku, qty in (("", 1), ("x", 0), ("x", -1)):
        try:
            service.add(sku, qty)
        except ValueError:
            pass
        else:
            raise AssertionError(f"accepted invalid {sku!r},{qty}")


def test_cli(tmp_path):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(WORKSPACE)
    db = tmp_path / "inv.db"

    def run(*args):
        return subprocess.run(
            [sys.executable, "-m", "inventory", "--db", str(db), *args],
            cwd=str(WORKSPACE), env=env, capture_output=True, text=True,
            timeout=30, check=False)

    added = run("add", "--sku", "a", "--qty", "2")
    assert added.returncode == 0, added.stderr
    assert json.loads(added.stdout) == {"sku": "a", "qty": 2}
    listed = run("list")
    assert json.loads(listed.stdout) == [{"sku": "a", "qty": 2}]
    total = run("total")
    assert json.loads(total.stdout) == {"total": 2}
    bad = run("add", "--sku", "", "--qty", "1")
    assert bad.returncode != 0
    assert bad.stderr.strip()
    assert bad.stdout.strip() == ""
