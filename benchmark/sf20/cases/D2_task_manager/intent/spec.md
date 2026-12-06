# Task Manager CLI

Goal: persistent tasks with explicit state transitions.

Invocation:

```
python -m tasks --db PATH add --title TITLE
python -m tasks --db PATH list
python -m tasks --db PATH start ID
python -m tasks --db PATH done ID
python -m tasks --db PATH delete ID
```

Requirements:

- Persist in SQLite at PATH; create it on first use.
- `add` prints `{"id": N, "title": "...", "status": "pending"}`; IDs start at 1
  and increase; blank title exits nonzero.
- `list` prints a JSON array in id order.
- `start ID` is allowed only from `pending` and changes status to `active`;
  prints the updated task.
- `done ID` is allowed only from `active` and changes status to `done`;
  prints the updated task.
- An invalid transition, unknown ID, or deletion of a missing ID exits nonzero
  with readable stderr and no stdout JSON.
- `delete ID` removes the task and prints `{"deleted": ID}`.
- Standard library only (sqlite3 allowed). No network.
