# Inventory Application (Four Components)

Goal: a small inventory CLI with explicit module interfaces.

Invocation:

```
python -m inventory --db PATH add --sku SKU --qty N
python -m inventory --db PATH list
python -m inventory --db PATH total
```

Required public interfaces:

- `inventory.models.Item`: a value object with `sku: str` and `qty: int`.
- `inventory.store.ItemStore(path)`: `add(item) -> None` and `list() -> list[Item]`,
  backed by SQLite.
- `inventory.service.InventoryService(store)`: `add(sku, qty) -> Item`,
  `list() -> list[Item]`, `total() -> int`.
  `add` trims sku, rejects empty sku and qty <= 0 with `ValueError`.
- `inventory.cli.main(argv) -> int`: CLI entrypoint.

Behavior:

- `add` prints `{"sku": "...", "qty": N}` and exits 0.
- `list` prints a JSON array of items in insertion order.
- `total` prints `{"total": N}`.
- Invalid input exits nonzero with readable stderr and no success JSON.
- Standard library only (sqlite3 allowed). No network.
