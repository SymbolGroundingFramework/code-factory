# Job Processor with Retry

Goal: process queued jobs exactly once, with bounded retry and idempotent runs.

Invocation:

```
python -m jobs --db PATH add --name NAME --action ok|fail_once|fail
python -m jobs --db PATH run
python -m jobs --db PATH status
```

Requirements:

- Persist jobs in SQLite at PATH; create it on first use.
- `add` prints `{"id": N, "name": "...", "action": "...", "status": "pending", "attempts": 0}`.
- `run` processes pending jobs in id order:
  - `ok` becomes `done` in one attempt;
  - `fail_once` becomes `done` on the second attempt, remaining `pending` after the first;
  - `fail` becomes `failed` after one attempt.
  Each attempt increments `attempts`.
- `run` prints `{"processed": P, "done": D, "failed": F, "pending": Q}` for this
  invocation only. Already-terminal jobs are never processed again.
- `status` prints `{"pending": P, "done": D, "failed": F}`.
- A second `run` after all work is complete processes nothing.
- Unknown action, blank name, or missing database on `run/status` exits nonzero
  with readable stderr and no stdout JSON.
- Standard library only (sqlite3 allowed). No network.
