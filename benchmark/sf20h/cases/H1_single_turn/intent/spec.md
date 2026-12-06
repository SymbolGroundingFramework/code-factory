# Single-turn LLM CLI

Goal: send one prompt to OpenRouter and print the response.

Invocation:

```
python -m llmcli --prompt "your question"
```

Requirements:

- Read the API key from `OPENROUTER_API_KEY`. Missing key exits nonzero with a
  readable stderr message; never print the key.
- Use `OPENROUTER_BASE_URL` if set (default `https://openrouter.ai/api/v1`);
  POST to `<base>/chat/completions`.
- Default model `deepseek/deepseek-v4.1-flash-1017`; allow `--model` override.
- Send `{"model": ..., "messages": [{"role": "user", "content": PROMPT}]}`.
- Print exactly the `choices[0].message.content` followed by a newline; exit 0.
- API/network errors exit nonzero with readable stderr and no assistant text.
- Do not write the key or full request headers to output or files.
- Standard library only; no other dependencies.
