# Multi-File Code Explainer

Goal: include several Python files in one LLM question.

Invocation:

```
python -m codeqa --files a.py b.py --question "explain"
```

Requirements:

- Accept two or more `--files` paths (repeat or space-separated as argparse
  supports); read each as UTF-8.
- Missing/unreadable file exits nonzero with readable stderr before network.
- Missing `OPENROUTER_API_KEY` exits nonzero before network.
- Use `OPENROUTER_BASE_URL` if set; POST `<base>/chat/completions`.
- Default model `deepseek/deepseek-v4.1-flash-1017`; allow `--model`.
- Send exactly one user message containing the question and every selected file
  exactly once, each preceded by a path header containing its path.
- Files appear in the order supplied.
- Print exactly the assistant content plus newline; exit 0.
- API errors exit nonzero with readable stderr. Never print/persist the key.
- Standard library only.
