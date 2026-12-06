# Context-Window Manager

Goal: chat with a bounded message-history budget.

Invocation:

```
python -m chatctx2 [--system TEXT] [--max-chars N]
```

Requirements:

- Read `OPENROUTER_API_KEY`; missing key exits nonzero before any network call.
- Use `OPENROUTER_BASE_URL` if set; POST `<base>/chat/completions`.
- Default model `deepseek/deepseek-v4.1-flash-1017`; allow `--model`.
- Default `--max-chars` is 4000.
- Optional `--system TEXT` adds a system message that is always preserved and
  always first.
- Before each request, the sum of all message `content` lengths MUST be <= N.
  Remove the oldest complete user/assistant turn first; never remove the system
  message or the newest user message.
- Remaining messages keep chronological order: system, then history, then newest
  user.
- Print `assistant: <content>` and append the reply to history.
- `/exit` exits 0 without a request; blank lines ignored; EOF exits 0.
- API errors exit nonzero with readable stderr. Standard library only.
