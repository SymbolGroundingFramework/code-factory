# CSV Cleaning Utility

Goal: clean a messy CSV file and report what changed.

Invocation:

```
python -m csvclean --in PATH --out PATH
```

Cleaning rules:

- Read a UTF-8 CSV with a header row.
- Header names are trimmed, lowercased, and spaces replaced with `_`.
- Every cell is trimmed of leading/trailing whitespace.
- Rows where every cell is empty are removed.
- Exact duplicate data rows are removed, keeping the first.
- Write the cleaned CSV with the same column order and a header row.
- Print exactly one JSON object to stdout:
  `{"rows_in": N, "rows_out": M, "removed": R}` where `removed = N - M`.
- Quoted fields containing commas MUST be preserved as single fields.
- A missing input file or duplicate header MUST exit nonzero with a readable
  stderr message and no stdout JSON.
- Standard library only. No network.
