# Branching DAG Executor

Goal: execute a branching plan and pass intermediate results to dependents.

Invocation:

```
python -m flowrun --plan PATH --out DIR
```

Plan: `{"tasks": [{"id": "T1", "op": "const", "value": "hello",
"depends_on": []}, ...]}`.

Supported ops:

- `const`: `value` string.
- `upper`: `input` string, may contain `${TASK_ID}` placeholders.
- `concat`: `parts` list of strings/placeholders.
- `write`: `path` relative to DIR and `input` string/placeholder.

Requirements:

- Resolve `${TASK_ID}` placeholders from completed tasks. A placeholder may
  reference only a direct or transitive dependency.
- Validate unique IDs, existing dependencies, no cycles, known ops, safe relative
  write paths inside DIR.
- Execute in a deterministic topological order; among ready tasks preserve plan
  order.
- `write` creates parent directories and writes the resolved text UTF-8.
- Print `{"executed": N, "order": [...], "files": [...],
  "outputs": {"T1": "...", ...}}` and exit 0.
- Invalid plan, unknown placeholder, cycle, unsafe path or failed write exits
  nonzero with readable stderr and does not claim success.
- Standard library only; no network.
