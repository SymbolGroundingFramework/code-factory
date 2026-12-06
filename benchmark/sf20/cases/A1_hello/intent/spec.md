# Hello CLI

Goal: the smallest runnable Python command-line program.

Invocation:

```
python -m hello
python -m hello --name Ada
```

Requirements:

- With no arguments, print exactly `Hello, world!` to stdout, followed by a
  newline, and exit 0.
- With `--name NAME`, print exactly `Hello, NAME!` followed by a newline and
  exit 0.
- An unknown option or `--name` without a value MUST exit nonzero and write a
  readable message to stderr.
- Standard library only, no network, no files.
