# Plan Executor

Goal: execute a dependency-ordered plan of file operations.

Invocation:

```
python -m executor --plan PATH --out DIR
```

Plan JSON:

```
{"tasks": [
  {"id": "T1", "op": "write", "path": "a.txt", "text": "A", "depends_on": []},
  {"id": "T2", "op": "append", "path": "a.txt", "text": "B", "depends_on": ["T1"]}
]}
```

Requirements:

- Validate: unique IDs, nonempty ops, dependencies exist, no cycle, paths are
  relative and stay inside DIR, op is `write` or `append`.
- Execute tasks in a valid topological order; a task runs only after all its
  dependencies.
- `write` replaces the file; `append` appends to it, creating it if absent.
- Print `{"executed": N, "order": ["T1", ...], "files": ["a.txt", ...]}` and
  exit 0. `files` is sorted unique relative paths written.
- Invalid plan, cycle, unknown dependency, unsafe path, or operation failure
  exits nonzero with readable stderr and does not claim success.
- Standard library only; no network.
