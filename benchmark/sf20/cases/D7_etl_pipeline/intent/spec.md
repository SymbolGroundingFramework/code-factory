# CSV to JSON ETL

Goal: transform a CSV into JSON while isolating malformed records.

Invocation:

```
python -m etl --in INPUT.csv --out OUTPUT.json
```

Input columns: `id,name,amount` (header required, exact names in any order).

Requirements:

- For each data row, validate:
  - `id` is a positive integer and unique in the file;
  - `name` is nonempty after trimming;
  - `amount` is a finite nonnegative number.
- Valid rows are written to OUTPUT.json as a JSON array in input order:
  `{"id": N, "name": "trimmed", "amount": 1.5}`.
- Invalid rows are skipped, not fatal. Print one JSON summary to stdout:
  `{"read": R, "written": W, "rejected": X, "errors": [{"line": N, "reason": "..."}]}`.
  `line` is the 1-based physical line number of the bad data row.
- A missing input, missing required header, or unwritable output exits nonzero
  with readable stderr and no stdout JSON.
- Output is written only after processing; a header-only file writes `[]`.
- Standard library only. No network.
