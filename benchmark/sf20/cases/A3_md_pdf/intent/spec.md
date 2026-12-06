# Markdown to PDF Converter

Goal: convert a simple Markdown document into a valid, readable one-page PDF.

Invocation:

```
python -m md2pdf --in PATH --out PATH
```

Scope for v1:

- Input is UTF-8 Markdown containing at most one `# Heading` line followed by
  one paragraph of ASCII text (letters, digits, spaces, punctuation).
- Output MUST be a PDF 1.4 document beginning with `%PDF-1.4` and ending with
  `%%EOF`.
- The PDF MUST contain a single page and the heading and paragraph text MUST be
  present as literal uncompressed ASCII in a content stream (so the text can be
  found by a byte search).
- A missing input file MUST exit nonzero, print a readable stderr message, and
  not create the output file.
- Standard library only. No network. No external PDF libraries.
