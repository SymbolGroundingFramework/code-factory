# Context-Aware Chat

Goal: a chat loop that sends the full prior conversation on every turn.

Invocation:

```
python -m chatctx [--system TEXT]
```

Requirements:

- Read `OPENROUTER_API_KEY`; missing key exits nonzero, readable stderr, no key
  printed.
- Use `OPENROUTER_BASE_URL` if set; POST to `<base>/chat/completions`.
- Default model `deepseek/deepseek-v4.1-flash-1017`; allow `--model`.
- Optional `--system TEXT` adds a leading `{"role": "system", ...}` message and
  preserves it in every request.
- For each nonblank stdin line other than `/exit`, send the complete history:
  prior user messages, prior assistant replies, then the new user message, all
  in chronological order.
- Print `assistant: <content>` and append that assistant reply to history.
- `/exit` exits 0 without a request; EOF exits 0; blank lines are ignored.
- API errors exit nonzero with readable stderr.
- Standard library only; never persist or print the key.
