# Text Statistics Utility

Goal: summarize a UTF-8 text file.

Invocation:

```
python -m textstats --in PATH
```

Requirements:

- Read the whole file as UTF-8.
- Print exactly one JSON object to stdout and exit 0:
  `{"lines": L, "words": W, "characters": C, "unique_words": U, "top": [...]}`
- `lines` is the number of lines (a trailing newline does not add a line).
- `words` are maximal runs of letters, digits and apostrophes; matching is
  case-insensitive. `characters` is the number of Unicode characters.
- `unique_words` counts distinct lowercase words.
- `top` is a list of the five most frequent words as
  `{"word": "...", "count": N}`, sorted by count descending then word ascending.
- An empty file is valid: zero counts and empty `top`.
- A missing file MUST exit nonzero with a readable stderr message and no stdout
  JSON.
- Standard library only. No network.
