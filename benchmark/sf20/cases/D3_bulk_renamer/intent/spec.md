# Bulk File Renamer

Goal: safely preview and apply a prefix rename to matching files.

Invocation:

```
python -m renamer --dir PATH --pattern GLOB --prefix PREFIX [--apply]
```

Requirements:

- Select regular files directly inside PATH whose names match GLOB (no
  recursion, no directories).
- New name is `PREFIX + original_name`. If a target already exists, or two
  selected files map to the same target, the command MUST exit nonzero with a
  readable stderr message and make no changes.
- Without `--apply`, print one JSON object and change nothing:
  `{"applied": false, "renames": [{"from": "...", "to": "..."}]}`.
- With `--apply`, perform the renames and print
  `{"applied": true, "renames": [...], "count": N}`.
- Entries are sorted by `from`.
- A missing directory, a non-directory path, or an empty prefix exits nonzero
  with readable stderr and no stdout JSON.
- Standard library only. No network.
