# Markdown to HTML Converter

Goal: convert a small, well-formed Markdown file into a standalone HTML file.

Invocation:

```
python -m mdhtml --in PATH --out PATH
```

Supported Markdown, exactly:

- `# Heading` becomes `<h1>Heading</h1>`
- `## Heading` becomes `<h2>Heading</h2>`
- `**bold**` becomes `<strong>bold</strong>`
- `*italic*` becomes `<em>italic</em>`
- `[text](https://example.com)` becomes `<a href="https://example.com">text</a>`
- Blank-line-separated non-heading text becomes `<p>...</p>`
- Unordered list lines starting `- ` become `<li>` items inside a `<ul>`

Requirements:

- Output is a UTF-8 HTML document beginning `<!DOCTYPE html>` and containing
  the converted body.
- Input is UTF-8. A missing input file MUST exit nonzero, write a readable
  stderr message, and not create the output file.
- Do not fetch links or perform network access. Standard library only.
- HTML-escape literal `<`, `>` and `&` in text before adding tags.
