# Log Analyzer

Goal: summarize a text log file and optionally filter by level.

Invocation:

```
python -m logscan --in PATH [--level LEVEL]
```

Log line format: `YYYY-MM-DD LEVEL message`. LEVEL is one of DEBUG, INFO,
WARN, ERROR.

Requirements:

- Stream the file; do not require loading it all into memory.
- Print one JSON object and exit 0:
  `{"lines": N, "malformed": M, "by_level": {"DEBUG": a, "INFO": b, "WARN": c, "ERROR": d}}`
  including all four level keys with counts (zero when absent).
- Lines that do not match the format, or have an unknown level, count as
  malformed and are not included in level counts.
- With `--level LEVEL`, include only that level's count under `by_level`;
  `lines` and `malformed` still cover the whole file. An unknown level exits
  nonzero with readable stderr and no stdout JSON.
- Blank lines count as malformed.
- A missing file exits nonzero with readable stderr and no stdout JSON.
- Standard library only. No network.
