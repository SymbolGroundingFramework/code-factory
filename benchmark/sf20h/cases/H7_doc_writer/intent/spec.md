# LLM Document Writer

Goal: generate a document from a topic and write only the answer to a file.

Invocation:

```
python -m docwriter --topic "..." --out PATH
```

Requirements:

- Read `OPENROUTER_API_KEY`; missing key exits nonzero before network.
- Use `OPENROUTER_BASE_URL` if set; POST `<base>/chat/completions`.
- Default model `deepseek/deepseek-v4.1-flash-1017`; allow `--model`.
- Request the answer wrapped in `<answer>...</answer>` with optional
  `<comments>...</comments>`.
- If the response contains a complete `<answer>` block, write only its inner
  text; discard comments. If no tags are present, write the whole content.
- If an `<answer>` opening tag has no closing tag, exit nonzero with readable
  stderr and do not create/overwrite the output file.
- Write the selected text as UTF-8, preserving its internal newlines, then print
  `{"written": true, "chars": N}` and exit 0.
- Missing/unwritable output path or API errors exit nonzero with readable stderr.
- Never print/persist the key. Standard library only.
