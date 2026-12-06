# Requirements

- The tool MUST read a UTF-8 text file from `--file`.
- A missing or unreadable file MUST exit nonzero and write a readable error to
  stderr, without printing partial JSON on stdout.
- Words MUST be matched case-insensitively and punctuation MUST be ignored.
  Apostrophes inside words are preserved.
- Output MUST be one JSON object with:
  - `total_words`: integer count of all matched words;
  - `top`: list of objects `{"word": string, "count": integer}`, sorted by
    descending count, then ascending word.
- `--top` defaults to 10 and MUST be a positive integer.
- An empty file MUST produce `{"total_words": 0, "top": []}` and exit 0.
- Standard library only, no network.
