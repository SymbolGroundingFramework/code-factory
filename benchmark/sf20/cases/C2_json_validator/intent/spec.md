# JSON Validator and Formatter

Goal: validate and pretty-print a JSON file.

Invocation:

```
python -m jsonfmt --in PATH [--indent N]
python -m jsonfmt --in PATH --check
```

Requirements:

- Read UTF-8 JSON from PATH.
- Without `--check`, print the parsed document as JSON to stdout with the given
  indent (default 2), a trailing newline, and exit 0. Preserve object key order.
- With `--check`, print nothing and exit 0 when valid.
- Invalid JSON MUST exit nonzero with a readable stderr message and no stdout
  JSON.
- A missing file MUST exit nonzero with a readable stderr message.
- `--indent` must be a non-negative integer; invalid values exit nonzero.
- Standard library only. No network.
