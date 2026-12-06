# PDF to DOCX Converter

Goal: extract the text of a simple PDF and produce a minimal valid DOCX file.

Invocation:

```
python -m pdf2docx --in PATH --out PATH
```

Scope for v1:

- Input PDF is a single-page PDF 1.4 whose text is stored as literal uncompressed
  ASCII inside one or more `Tj` or `TJ` content-stream operators. No encryption,
  compression, images or embedded fonts.
- Output MUST be a ZIP-based DOCX package containing at least:
  - `[Content_Types].xml`
  - `word/document.xml`
- The extracted text MUST appear in `word/document.xml`.
- A missing input file MUST exit nonzero, print a readable stderr message, and
  not create the output file.
- Standard library only. No network. No external PDF/DOCX libraries.
