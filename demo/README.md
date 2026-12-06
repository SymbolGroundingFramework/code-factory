# Demo Intent

A tiny INTENT corpus for a word-frequency CLI.

Files:

- `concept.md` — purpose and workflow
- `requirements.md` — required behavior
- `notes.txt` — decisions and rejected ideas

Build it:

```cmd
py -3.12 -m code_factory build --intent demo\intent --out demo\out
```

Then inspect `demo\out\SUMMARY.md` and run:

```cmd
cd demo\out\workspace
py -3.12 -m wordfreq --help
```

Generated output is not committed; `.gitignore` excludes `demo/*/out*/`.
