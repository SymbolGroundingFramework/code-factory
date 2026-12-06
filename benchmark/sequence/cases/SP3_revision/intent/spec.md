# Failure-Driven Plan Revision

Goal: execute a plan, revise the failed task once from supplied evidence, and resume.

Invocation:

```
python -m replanner --plan PATH --revision PATH --out DIR
```

Plan tasks: `{"id","op","depends_on",...}` with ops `write`, `append`,
`require` (requires an existing relative file inside DIR; fails if absent).

Revision file:

```
{"failed_task": "T2", "replacement": [
  {"id": "T2a", "op": "write", "path": "needs.txt", "text": "fixed",
   "depends_on": ["T1"]}
]}
```

Requirements:

- Execute tasks in dependency order. If a task fails, stop before dependents.
- If the failed task ID matches the revision, replace it with the replacement
  tasks (validate IDs/dependencies) and continue from there. Apply at most once.
- Completed earlier effects must be preserved; completed tasks must not rerun.
- Replacement IDs may satisfy later dependencies; the final plan must complete.
- Print `{"status": "complete", "revisions": 1, "order": [...]}`; exit 0.
- Missing/no-matching revision, invalid replacement, cycle, unsafe path, or
  repeated failure exits nonzero with readable stderr; do not claim success.
- Standard library only; no network.
