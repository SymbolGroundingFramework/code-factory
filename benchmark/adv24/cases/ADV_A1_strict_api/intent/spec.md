# Strict JSON Orders API

Goal: implement an exact JSON request/response contract.

Invocation:

```
python -m strictapi --port PORT
```

`POST /orders` request, exactly these allowed keys:

```
{"customer_id": "c1", "items": [{"sku": "a", "qty": 2}], "note": null}
```

- `customer_id`: nonempty string, required.
- `items`: nonempty array, required; each item exactly `sku` (nonempty string)
  and `qty` (integer > 0; booleans are not integers). No extra item keys.
- `note`: string or null; optional, defaults to null.
- Any unknown key at any level is rejected.

Success: HTTP 201 and exactly
`{"order_id": N, "customer_id": "...", "items": [...], "total_items": T, "note": ...}`
with `total_items` the sum of quantities.

Errors: HTTP 400 with exactly
`{"error": {"code": "invalid_request", "message": "..."}}`.
Unknown route: HTTP 404 with `{"error": {"code": "not_found", "message": "..."}}`.

`GET /orders/{id}` returns the stored order (same success shape) or 404.
In-memory state. Standard library only. No network.
