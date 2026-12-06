# Structured JSON Generator

Goal: request a JSON object from the LLM, validate it, and save it.

Invocation:

```
python -m jsongen --request "..." --out PATH
```

Required schema, exactly these keys:

```
{"title": string, "tags": [string, ...], "score": integer 0..100}
```

Requirements:

- Read `OPENROUTER_API_KEY`; missing key exits nonzero before network.
- Use `OPENROUTER_BASE_URL` if set; POST `<base>/chat/completions`.
- Default model `deepseek/deepseek-v4.1-flash-1017`; allow `--model`.
- Accept either bare JSON or a single fenced ```json block in the response.
- Reject with nonzero exit and readable stderr, without creating/overwriting the
  output file: malformed JSON, a non-object, missing/extra keys, wrong types,
  tags containing non-strings, score outside 0..100 or non-integer.
- On success write the validated JSON as UTF-8 and print
  `{"written": true, "fields": 3}`; exit 0.
- Never print/persist the key. Standard library only.
