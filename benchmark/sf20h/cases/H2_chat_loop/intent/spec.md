# Interactive Chat Loop

Goal: a terminal chat loop that sends each user message to OpenRouter.

Invocation:

```
python -m chatcli
```

Requirements:

- Read the API key from `OPENROUTER_API_KEY`; missing key exits nonzero with
  readable stderr and never prints the key.
- Use `OPENROUTER_BASE_URL` if set (default `https://openrouter.ai/api/v1`);
  POST to `<base>/chat/completions`.
- Default model `deepseek/deepseek-v4.1-flash-1017`; allow `--model` override.
- Read user messages line by line from stdin.
- Blank/whitespace-only lines are ignored and make no request.
- `/exit` ends the loop with exit 0 and makes no request.
- For each other line, send `messages: [{"role": "user", "content": LINE}]`,
  print `assistant: <choices[0].message.content>` followed by a newline.
- API/network errors print a readable stderr message and exit nonzero.
- EOF after valid input exits 0.
- Do not print or persist the key. Standard library only.
