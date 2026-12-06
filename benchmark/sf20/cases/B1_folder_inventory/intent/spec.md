# Folder Inventory and Duplicate Finder

Goal: inventory a folder tree and find byte-identical duplicate files.

Invocation:

```
python -m folderinv PATH
```

Requirements:

- Recursively walk PATH, including regular files only. Do not follow symlinks.
- Print exactly one JSON object to stdout and exit 0:
  `{"files": N, "dirs": D, "total_bytes": B, "duplicates": [...]}`
- `files` counts regular files; `dirs` counts directories below PATH, excluding
  PATH itself; `total_bytes` is the sum of file sizes.
- `duplicates` contains one object per group of two or more byte-identical files:
  `{"sha256": "...", "size": N, "paths": ["relative/path", ...]}`.
  Paths are relative to PATH, use `/`, and are sorted. Groups are sorted by
  `sha256`. Unique files produce no group.
- A missing path, or a path that is not a directory, MUST exit nonzero with a
  readable stderr message and no stdout JSON.
- Standard library only. No network.
