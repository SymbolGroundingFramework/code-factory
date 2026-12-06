# Backup and Restore

Goal: create, verify and restore a directory archive with the standard library.

Invocation:

```
python -m backup create --source DIR --archive FILE
python -m backup verify --archive FILE
python -m backup restore --archive FILE --target DIR
```

Requirements:

- `create` writes a ZIP archive containing every regular file under SOURCE,
  stored by path relative to SOURCE, and prints
  `{"created": true, "files": N}`; exit 0.
- `verify` opens the archive, checks every member CRC, and prints
  `{"valid": true, "files": N}`; a corrupt or missing archive exits nonzero with
  readable stderr and no stdout JSON.
- `restore` extracts into TARGET. TARGET must not exist or must be an empty
  directory; otherwise exit nonzero without modifying it. On success print
  `{"restored": true, "files": N}`.
- Restored files must be byte-identical to the source files.
- Archive paths must not escape TARGET on restore.
- Missing source or archive exits nonzero with readable stderr.
- Standard library only. No network.
