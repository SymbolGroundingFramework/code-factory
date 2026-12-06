# Personal Expense Tracker

Goal: a local command-line expense tracker with persistent storage.

Invocation:

```
python -m expenses --db PATH add --date YYYY-MM-DD --category NAME --amount 12.50
python -m expenses --db PATH list
python -m expenses --db PATH summary
```

Requirements:

- `add` stores one expense and prints exactly one JSON object:
  `{"id": N, "date": "...", "category": "...", "amount": 12.5}` and exits 0.
  IDs start at 1 and increase.
- `list` prints a JSON array of stored expenses, in insertion order, and exits 0.
- `summary` prints one JSON object mapping each category to its total amount,
  e.g. `{"food": 22.5, "travel": 10.0}`, and exits 0.
- Data persists across separate process invocations in PATH.
- An invalid date, a non-positive or non-numeric amount, or an unknown
  subcommand MUST exit nonzero with a readable stderr message and no stdout JSON.
- Missing database file is created on first use.
- Standard library only. No network. No external services.
