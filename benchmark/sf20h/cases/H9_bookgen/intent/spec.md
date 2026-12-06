# Book Outline and Chapter Writer

Goal: generate a short book through a sequence of LLM calls.

Invocation:

```
python -m bookgen --topic "..." --chapters 3 --out DIR
```

Requirements:

- `--chapters` must be 2..5.
- Read `OPENROUTER_API_KEY`; missing key exits nonzero before network.
- Use `OPENROUTER_BASE_URL`; POST `<base>/chat/completions`; default model
  `deepseek/deepseek-v4.1-flash-1017`; allow `--model`.
- Call 1 requests a JSON outline: `{"chapters": ["title", ...]}` with exactly N
  nonempty string titles.
- Then make exactly one call per chapter in order. Each chapter prompt includes
  the book topic, the chapter number, and that chapter title.
- Write `DIR/book.md` with `# TOPIC`, then for each chapter
  `## Chapter K: TITLE` followed by its generated text, in order.
- Print `{"chapters": N, "calls": N+1, "out": "book.md"}`; exit 0.
- If any call fails, malformed outline, or wrong chapter count, exit nonzero
  with readable stderr and do not write a partial book.
- Never print/persist the key. Standard library only.
