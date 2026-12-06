# Document Index and Search

Goal: incrementally index text documents and search them.

Invocation:

```
python -m docindex --db PATH index --dir DIR
python -m docindex --db PATH search --query "term1 term2"
```

Requirements:

- `index` recursively indexes `.txt` files under DIR into SQLite at PATH.
  It is incremental: unchanged files (same path, size and mtime) are not
  re-read; changed files are updated; indexed files that no longer exist are
  removed. Print `{"indexed": A, "updated": U, "removed": R, "total": T}`.
- Search lowercases the query, splits on whitespace, and requires every term to
  appear in a document. Score is the total occurrence count of all query terms
  in that document. Print a JSON array of
  `{"path": "relative/path", "score": N}`, sorted by score descending then path
  ascending. No match prints `[]`.
- Files are tokenized as maximal runs of letters and digits, lowercased.
- Missing directory, missing database for search, or an empty query exits
  nonzero with readable stderr and no stdout JSON. Searching an unindexed DB
  returns `[]`.
- Standard library only (sqlite3 allowed). No network.
