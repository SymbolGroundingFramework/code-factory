# Responsive Personal Website Generator

Goal: generate a small static personal website.

Invocation:

```
python -m sitebuilder --out DIR
```

Requirements:

- Create `DIR/index.html` and `DIR/styles.css`; create DIR if needed.
- The page contains: the name `Ada Example` as the main heading, a tagline,
  sections with ids `about`, `projects`, and `contact`, a navigation bar linking
  to all three, at least two project entries, and a `mailto:` contact link.
- Include `<meta name="viewport" content="width=device-width, initial-scale=1">`.
- CSS includes at least one `@media` rule with `max-width` for narrow screens.
- No external fonts, scripts, images or network URLs. Self-contained CSS.
- Print `{"generated": true, "files": ["index.html", "styles.css"]}` and exit 0.
- Invalid or unwritable output directory exits nonzero with readable stderr.
- Standard library only.
