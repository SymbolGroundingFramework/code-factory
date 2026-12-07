# Hierarchical Integration Experiment

Four explicit components in one Python package:

- `models.Item`
- `store.ItemStore` (SQLite)
- `service.InventoryService`
- `cli.main`

## Result

```text
build: clean, 1 tranche
independent acceptance: 2/2 PASS
10 calls, $0.0139
```

Acceptance verified:

- each public interface imports and behaves as specified;
- service validation rejects blank SKU and non-positive quantity;
- store persistence and insertion order;
- CLI add/list/total JSON;
- invalid CLI input exits nonzero with no success JSON.

## Limitation

The factory produced the four modules inside a single tranche. This demonstrates
multi-module construction and interface integration, not multi-tranche
hierarchical acceptance aggregation. No parent/child work-package structure was
exercised.

## Evidence

`benchmark/hierarchy/inventory/` — intent, acceptance, output.
