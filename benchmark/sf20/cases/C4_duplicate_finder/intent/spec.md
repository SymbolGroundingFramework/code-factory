# Duplicate File Finder

Goal: find byte-identical files under a folder.

Invocation:

```
python -m dupfind PATH
```

Requirements:

- Recursively scan regular files under PATH. Do not follow symlinks.
- Print exactly one JSON object to stdout and exit 0:
  `{"groups": [{"sha256": "...", "size": N, "paths": ["..."]}]}`.
- A group contains two or more byte-identical files. Paths are relative to PATH,
  use `/`, and are sorted. Groups are sorted by `sha256`.
- Files with unique content do not appear.
- A missing path or a non-directory path MUST exit nonzero with a readable
  stderr message and no stdout JSON.
- Empty files may form a group only when there are at least two.
- Standard library only. No network.
