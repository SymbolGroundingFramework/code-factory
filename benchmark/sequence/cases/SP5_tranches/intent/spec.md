# Multi-Tranche Integration Manager

Goal: apply coherent tranches in order and preserve regression tests.

Invocation:

```
python -m tranchemgr --plan PATH --out DIR
```

Plan:

```
{"tranches": [
  {"id": "T1", "files": [{"path": "calc.py", "content": "..."},
                          {"path": "test_calc.py", "content": "..."}]},
  {"id": "T2", "files": [{"path": "stats.py", "content": "..."},
                          {"path": "test_stats.py", "content": "..."}]}
]}
```

Requirements:

- Validate tranches: nonempty unique IDs, 1..20 tranches, nonempty files, `.py`
  paths only, relative and inside DIR, unique paths across the plan (new files
  only; no overwrite of a prior tranche).
- Apply tranches in order. After each tranche, run the complete accumulated
  pytest suite (`python -m pytest -q`) with cwd=DIR.
- If the suite fails after a tranche, stop immediately, keep already-applied
  files and report the failing tranche; do not apply later tranches and do not
  claim completion.
- On success print
  `{"status": "complete", "tranches": ["T1","T2"], "tests_passed": true}`;
  exit 0.
- On failure print
  `{"status": "failed", "tranche": "T2", "tests_passed": false}`; exit nonzero.
- Invalid plan, unsafe path, duplicate path or write failure exits nonzero with
  readable stderr and does not claim success.
- Standard library only; no network.
