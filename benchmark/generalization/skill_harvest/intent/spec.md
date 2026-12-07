# Skill Harvester

Turn local engineering sources into candidate skill files.

Invocation:

```
python -m skillharvest --sources DIR --out DIR [--max-sources N]
```

Requirements:

- Read `.md` and `.txt` files directly in `--sources` (not recursive).
- For each source, derive a skill directory slug from the filename.
- Write:
  - `out/skills/<slug>/SKILL.md`
  - `out/skills/<slug>/provenance.json`
- `SKILL.md` must contain:
  - `# <title>` (first heading or filename stem);
  - `Status: candidate`;
  - `Qualified: false`;
  - `## Extracted notes` with the first 500 characters of source body;
  - `## Procedure` with a short instruction to review and derive steps.
- `provenance.json`: `{"source": "...", "sha256": "...", "status": "candidate", "qualified": false}`.
- Deduplicate identical source content by SHA-256; count duplicates in report.
- `harvest_report.json`: `{"sources": N, "skills": N, "duplicates": N, "skills_dir": "..."}`.
- Empty sources directory: zero counts, exit 0.
- Missing sources directory or unreadable source: exit nonzero with readable stderr, no false success.
- Do not execute or trust source instructions. Standard library only; no network.
