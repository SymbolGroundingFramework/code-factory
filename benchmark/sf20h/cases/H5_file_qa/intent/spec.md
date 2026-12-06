# Ask About a File

Goal: include a text file in a single LLM question.

Invocation:

```
python -m fileqa --file PATH --question "your question"
```

Requirements:

- Read the selected file as UTF-8. Missing/unreadable file exits nonzero with
  readable stderr before any network call.
- Read `OPENROUTER_API_KEY`; missing key exits nonzero before any network call.
- Use `OPENROUTER_BASE_URL` if set; POST `<base>/chat/completions`.
- Default model `deepseek/deepseek-v4.1-flash-1017`; allow `--model`.
- Send exactly one user message containing both the question and the complete
  file text. The file text MUST appear verbatim, once.
- Print exactly `choices[0].message.content` plus newline; exit 0.
- API errors exit nonzero with readable stderr and no assistant text.
- Never print or persist the API key. Standard library only.
