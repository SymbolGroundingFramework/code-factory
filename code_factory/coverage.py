"""Obligation coverage reconciliation.

The factory verifies behaviour with generated tests, and those tests are the least
reliable part of it. A stated obligation can therefore disappear: the code omits
it, the generated tests never check it, and every stage reports success.

This module implements the owner's review pattern as a reusable capability:

  1. extract obligations that carry an explicit ID from an authoritative document
     into a durable register (never silently replaced by a smaller list);
  2. ask for an evidence-based status per obligation — SATISFIED, MISSING,
     PARTIAL, UNDETERMINED — with a source reference for the finding;
  3. discard findings that cite an ID the register does not contain, so a reviewer
     cannot invent requirements or symbols (the round-17 failure).

Findings are advisory. Nothing here repairs code; callers decide.
"""
from __future__ import annotations

import json
import re

VALID_STATUSES = ("SATISFIED", "MISSING", "PARTIAL", "UNDETERMINED")
ID_PATTERN = re.compile(r"\b(?:REQ|NAS|AKM-(?:CMP|IF)|DEC|RISK)-\d+\b")

EXTRACT_SYSTEM = """You extract normative obligations from an engineering
specification. Return JSON only:

{"obligations": [{"id": "REQ-001", "statement": "one sentence, testable",
                  "source_ref": "section or line reference"}]}

Rules:
- Include only obligations that carry an explicit identifier in the text.
- Never invent an identifier and never renumber.
- One obligation per identifier, even if the document mentions it repeatedly.
- Keep statements concrete: what must be true, not what the component is called.
- If the document has no identifiers, return an empty list."""

REVIEW_SYSTEM = """You inspect an implementation against a list of obligations.

For each obligation return exactly one status:
  SATISFIED     the code demonstrably implements it
  PARTIAL       some required behaviour exists, some does not
  MISSING       no implementation of the required behaviour exists
  UNDETERMINED  the evidence is insufficient to decide

Return JSON only:
{"findings": [{"id": "REQ-001", "status": "PARTIAL",
               "evidence": "file.py:120 emits ... but ...",
               "gap": "precise description of what is absent, or empty",
               "falsifier": "the concrete input or command that would expose the gap",
               "corrective": "smallest change that would satisfy it, or empty"}]}

Rules:
- Cite a file and line for every SATISFIED or PARTIAL finding.
- A finding of PARTIAL or MISSING MUST name a falsifier: a specific input
  document, CLI invocation or data value that would fail if the gap is real.
  Give the actual value, not "a table" or "some input".
- If you cannot construct such a case, you do not have a finding: return
  UNDETERMINED with the evidence you do have.
- Do not infer compliance from a similarly named function. Behaviour matters.
- Never propose a requirement or symbol that is not in the obligation list."""


def normalise_obligations(payload: dict) -> list[dict]:
    """Keep only well-formed, identified obligations; dedupe by id."""
    seen: dict[str, dict] = {}
    for item in payload.get("obligations") or []:
        if not isinstance(item, dict):
            continue
        identifier = str(item.get("id", "")).strip()
        statement = str(item.get("statement", "")).strip()
        if not ID_PATTERN.fullmatch(identifier) or not statement:
            continue
        if identifier in seen:
            continue
        seen[identifier] = {"id": identifier, "statement": statement,
                            "source_ref": str(item.get("source_ref", "")).strip()}
    return [seen[key] for key in sorted(seen)]


def merge_register(existing: list[dict], incoming: list[dict]) -> list[dict]:
    """Cumulative register: additions only, never a smaller replacement."""
    merged = {item["id"]: dict(item) for item in existing}
    for item in incoming:
        merged.setdefault(item["id"], item)
    return [merged[key] for key in sorted(merged)]


def normalise_findings(payload: dict, register: list[dict]) -> tuple[list[dict], list[str]]:
    """Keep findings that cite a registered obligation; report the rest."""
    known = {item["id"] for item in register}
    findings: list[dict] = []
    invented: list[str] = []
    for item in payload.get("findings") or []:
        if not isinstance(item, dict):
            continue
        identifier = str(item.get("id", "")).strip()
        if identifier not in known:
            invented.append(identifier or "<missing id>")
            continue
        status = str(item.get("status", "")).strip().upper()
        if status not in VALID_STATUSES:
            status = "UNDETERMINED"
        falsifier = str(item.get("falsifier", "")).strip()
        if status in ("MISSING", "PARTIAL") and not falsifier:
            # An ungrounded finding is not actionable and, worse, would authorise
            # a repair. Demote it rather than trust it.
            status = "UNDETERMINED"
            gap = str(item.get("gap", "")).strip()
        else:
            gap = str(item.get("gap", "")).strip()
        findings.append({
            "id": identifier,
            "status": status,
            "evidence": str(item.get("evidence", "")).strip(),
            "gap": gap,
            "falsifier": falsifier,
            "corrective": str(item.get("corrective", "")).strip(),
        })
    return findings, invented


def unsatisfied(findings: list[dict]) -> list[dict]:
    return [item for item in findings if item["status"] in ("MISSING", "PARTIAL")]


def summary(findings: list[dict]) -> dict:
    counts = {status: 0 for status in VALID_STATUSES}
    for item in findings:
        counts[item["status"]] = counts.get(item["status"], 0) + 1
    return counts


def extract_obligations(client, spec_text: str) -> list[dict]:
    payload = client.complete_json(EXTRACT_SYSTEM, spec_text[:60000])
    return normalise_obligations(payload)


def review_obligations(client, register: list[dict], code_text: str) -> tuple[list[dict], list[str]]:
    user = json.dumps({
        "obligations": [{"id": item["id"], "statement": item["statement"]}
                        for item in register],
        "implementation": code_text[-60000:],
    }, indent=2)
    payload = client.complete_json(REVIEW_SYSTEM, user)
    return normalise_findings(payload, register)
