# Minimal LLM Bootstrapper — Frozen Benchmark Specification

**Status:** FROZEN for construction by the software factory. The factory must not
edit this file or the acceptance suite. DSH may not supply an implementation plan
or source.

## Purpose

A bounded, standalone Python bootstrapper that turns one Markdown specification
into a small set of source files using one LLM call. This is the benchmark
application, not the factory.

## Invocation

```
python -m miniboot build --spec SPEC.md --out DIR [--max-files N]
```

## Requirements

- Read SPEC as UTF-8. Missing/unreadable spec exits nonzero with readable stderr.
- Read `OPENROUTER_API_KEY`; missing key exits nonzero before any network call.
- Use `OPENROUTER_BASE_URL` if set; POST `<base>/chat/completions`.
- Default model `deepseek/deepseek-v4.1-flash-1017`; `--model` overrides.
- Send exactly one user message containing the complete spec text and a request
  for JSON `{"files": [{"path": "...", "content": "..."}]}`.
- `--max-files` defaults to 10; values < 1 or > 20 exit nonzero.
- Validate before writing:
  - response is a JSON object with exactly one key `files`;
  - `files` is a nonempty array of objects with exactly `path` and `content`;
  - every path is relative, ends in `.py`, has no `..` or absolute prefix,
    is unique, and stays inside DIR;
  - every content is a nonempty string; total content <= 128 KiB.
- Only after all validation, create DIR and write every file UTF-8.
- Print exactly `{"status": "built", "files": ["a.py", ...]}`; exit 0.
- Do not execute generated code, install packages, or access the network except
  the single OpenRouter call.
- Invalid response, path, duplicate, size or write failure exits nonzero with
  readable stderr and does not claim success. Best effort: write no files if
  validation fails.
- Never print or persist the API key. Standard library only.

## Independent acceptance

`acceptance/` contains the frozen verifier:

- deterministic mock server checks request shape, model, spec inclusion, file
  writing and all negative paths;
- optional bounded live test only when `MINIBOOT_LIVE=1`, using a tiny spec and
  real OpenRouter credentials. It is not run by default and is reported
  separately.

## Budgets

- One LLM call per build; no retries inside the application.
- max 10 files; 128 KiB total.
- one live build max when explicitly enabled.
- no owner Git/PR actions.

## Non-goals

Not a general workflow engine, not the factory, not a multi-agent system, does
not execute generated code, does not manage repositories.
