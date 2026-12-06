# Tool-Call Dispatcher

Goal: select and invoke one allowed tool from a JSON request.

Invocation:

```
python -m tooldispatch --request '{"tool":"calculator","args":{"expression":"2+3*4"}}'
```

Allowed tools:

- `calculator`: args `{"expression": "..."}` with integers, `+ - * /`,
  parentheses and spaces only. Return the numeric result.
- `file_reader`: args `{"path": "..."}`. Read a UTF-8 file within the current
  workspace; path must be relative and stay inside it. Return the text.
- `timestamp`: args `{}`. Return the current UTC time in ISO-8601 with `Z`.

Requirements:

- Print exactly one JSON object: `{"tool": "...", "result": ...}`; exit 0.
- Invalid request JSON, unknown tool, missing/extra args, wrong arg types, unsafe
  path or tool failure exits nonzero with readable stderr and no stdout JSON.
- Never execute arbitrary Python; calculator must parse safely.
- Invoke exactly the selected tool, no extra calls.
- Standard library only; no network.
