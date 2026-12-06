# Restartable Task Sequence

Goal: execute a plan with durable progress and resume without duplicate effects.

Invocation:

```
python -m resumer --plan PATH --state PATH --out DIR --max-steps N
```

Plan: `{"tasks": [{"id": "T1", "op": "append", "path": "log.txt",
"text": "A", "depends_on": []}, ...]}`. Ops: `write`, `append`.

Requirements:

- Execute at most N pending tasks per invocation, in dependency order.
- Persist completed task IDs and outputs to STATE atomically after each task.
- On restart, load STATE and continue; completed tasks MUST NOT run again.
- Print `{"status": "paused"|"complete", "completed": [...]}`; exit 0.
- If all tasks are complete, a rerun changes no files and reports complete.
- Invalid plan, invalid/corrupt state, state/plan ID mismatch, unsafe path or
  write failure exits nonzero with readable stderr and does not falsely claim
  completion.
- Standard library only; no network.
