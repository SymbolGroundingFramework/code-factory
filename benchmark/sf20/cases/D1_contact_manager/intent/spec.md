# Contact Manager

Goal: a local contact manager with SQLite persistence, search and updates.

Invocation:

```
python -m contacts --db PATH add --name NAME --email EMAIL --phone PHONE
python -m contacts --db PATH list [--query TEXT]
python -m contacts --db PATH update ID [--name NAME] [--email EMAIL] [--phone PHONE]
python -m contacts --db PATH delete ID
```

Requirements:

- Data persists in a SQLite database at PATH; the file is created on first use.
- `add` validates email contains exactly one `@` with nonempty sides; invalid
  input exits nonzero with readable stderr and no stdout JSON. On success print
  one JSON object `{"id": N, "name": "...", "email": "...", "phone": "..."}`
  and exit 0. IDs start at 1 and increase.
- `list` prints a JSON array in id order. With `--query TEXT`, include only
  contacts whose name, email or phone contains TEXT case-insensitively.
- `update ID` changes only supplied fields and prints the updated contact.
  Unknown ID exits nonzero with readable stderr and no stdout JSON.
- `delete ID` removes the contact and prints `{"deleted": ID}`. Unknown ID exits
  nonzero.
- Invalid email on add or update exits nonzero.
- Standard library only (sqlite3 is allowed). No network.
