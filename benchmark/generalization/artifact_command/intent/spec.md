# Artifact Generator (non-pytest verification)

Build a small Python CLI that writes a JSON artifact. Verification is an
executable command, not pytest.

Invocation:

```
python -m artifactgen --out PATH
```

Requirements:

- Write `{"status": "ok", "items": [{"name": "a", "qty": 2}], "total": 2}`
  to PATH as UTF-8 JSON.
- Print nothing required; exit 0 on success.
- If PATH's parent does not exist or is not writable, exit nonzero with readable
  stderr and do not claim success.
- Standard library only; no network.
