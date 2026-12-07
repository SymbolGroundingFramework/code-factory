# Skill Harvester — Result

Factory-built upstream app (local-source version).

## Acceptance

```text
build: clean, verified
independent acceptance: 2/2 PASS
11 calls, $0.0252
```

Passes:

- candidate `SKILL.md` per source;
- `Status: candidate` and `Qualified: false`;
- provenance with source and SHA-256;
- duplicate content deduped;
- empty directory succeeds;
- missing directory fails with no report.

## Real run

```cmd
py -3.12 -m skillharvest --sources C:\multimedia\knowledge\youtube_harvesting \
  --out C:\temp\harvest_real
```

Result: 3 sources, 3 candidate skills, 0 duplicates. Outputs are candidate skills
only. Nothing was executed or qualified.

## Application score

**excellent for its declared local-source scope** — clean build, acceptance pass,
useful output, honest candidate status.

## Factory score

**good** — app built and accepted; generated tests green this time.

## Limits

- local filesystem sources only;
- no web/YouTube search or transcript download yet;
- notes are excerpted, not yet a strong procedural synthesis;
- no LLM extraction or dedupe beyond exact hash;
- no qualification.
