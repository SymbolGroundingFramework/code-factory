# Bounded Multi-Step LLM Workflow

Goal: run a fixed number of sequential LLM steps, carrying results forward.

Invocation:

```
python -m flowllm --objective "..." --steps N --out FILE
```

Requirements:

- Read `OPENROUTER_API_KEY`; missing key exits nonzero before network.
- Use `OPENROUTER_BASE_URL`; POST `<base>/chat/completions`; default model
  `deepseek/deepseek-v4.1-flash-1017`; allow `--model`.
- `--steps` must be 1..5; otherwise exit nonzero before any call.
- Make exactly N sequential calls. Call 1 includes the objective. Each later call
  includes the previous assistant result and the step number.
- On HTTP 5xx or transport failure, retry the same step once; on a second failure
  exit nonzero with readable stderr. Do not retry 4xx.
- Do not write the output file until all steps succeed. Final file contains the
  last assistant result exactly, UTF-8.
- Print `{"steps": N, "calls": C}`; exit 0.
- Never print/persist the key. Standard library only.
