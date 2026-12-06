# Multi-Tranche Integration (Behavioral Core)

Goal: apply tranches in order and stop on regression, with file effects as evidence.

Invocation:

```
python -m tranchemgr2 --plan PATH --out DIR
```

Plan: `{"tranches": [{"id": "...", "files": [{"path": "...", "content": "..."}]}]}`.

Requirements:

- Validate 1..20 tranches, unique IDs, nonempty `.py` files, relative unique paths
  inside DIR.
- Apply tranches in order. After each, run the complete accumulated pytest suite
  with cwd=DIR and DIR on PYTHONPATH.
- If the suite fails, stop, keep already-applied files, apply no later tranche,
  exit nonzero with readable stderr. No failure JSON is required.
- On success print `{"status": "complete", "tranches": ["T1", ...]}` and exit 0.
- Unsafe/duplicate paths or invalid plan exit nonzero without claiming success.
- Standard library only; no network.
