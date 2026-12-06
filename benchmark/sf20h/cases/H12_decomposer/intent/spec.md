# Recursive Task Decomposer

Goal: recursively decompose an objective until every leaf is implementation-ready.

Invocation:

```
python -m decomposer --objective "..." --max-depth 3 --out PATH
```

Requirements:

- Read `OPENROUTER_API_KEY`; missing key exits nonzero before network.
- Use `OPENROUTER_BASE_URL`; POST `<base>/chat/completions`; default model
  `deepseek/deepseek-v4.1-flash-1017`; allow `--model`.
- Decompose recursively. For each task, request JSON:
  `{"ready": bool, "children": [{"title": "...", "contract": "..."}]}`.
- A ready task is a leaf and may have no children. A non-ready task MUST have at
  least two nonempty children, each with a nonempty contract.
- Recurse into each child in order. Stop at `--max-depth`; exceeding it is an
  error, not a silent truncation.
- Write the resulting tree as JSON to PATH:
  `{"objective": "...", "ready": false, "children": [...]}` where each node has
  `title`, `ready`, and either `children` or `contract`.
- Print `{"leaves": L, "calls": C}`; exit 0.
- Malformed response, ready task with children, non-ready with fewer than two
  children, depth overflow, or API error exits nonzero with readable stderr and
  does not create a partial output.
- Never print/persist the key. Standard library only.
