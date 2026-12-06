# Multi-Step Task Planner

Goal: turn an objective into a validated dependency-aware task plan.

Invocation:

```
python -m planner --objective "..." --out PATH
```

Requirements:

- Read `OPENROUTER_API_KEY`; missing key exits nonzero before network.
- Use `OPENROUTER_BASE_URL`; POST `<base>/chat/completions`; default model
  `deepseek/deepseek-v4.1-flash-1017`; allow `--model`.
- Request JSON: `{"tasks": [{"id": "T1", "goal": "...",
  "depends_on": ["T0"], "output": "..."}]}`.
- Validate: at least two tasks; unique nonempty string IDs; nonempty goals and
  outputs; every dependency refers to another task in the plan; no self-edge;
  no cycle.
- On success write the validated JSON to PATH and print
  `{"tasks": N, "written": true}`; exit 0.
- Malformed JSON, missing keys, bad types, unknown dependency, or cycle exits
  nonzero with readable stderr and does not create/overwrite PATH.
- Never print/persist the key. Standard library only.
