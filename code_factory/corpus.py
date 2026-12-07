"""Stage 0: heterogeneous corpus ingestion, segmentation and atomic claims.

Deterministic, bounded and provenance-preserving. Large corpora are read file by
file and section by section; nothing is concatenated into one model prompt.
"""
from __future__ import annotations

import ast
import hashlib
import re
from pathlib import Path

from code_factory import inventory as inventory_mod

HEADING = re.compile(r"^(#{1,6})\s+\S")
GOAL = re.compile(r"^\s*(goal|purpose|objective)\s*:\s*(.+)$", re.IGNORECASE)
DECISION = re.compile(r"^\s*decision\s*:\s*(.+)$", re.IGNORECASE)
ASSUMPTION = re.compile(r"^\s*assumption\s*:\s*(.+)$", re.IGNORECASE)
QUESTION = re.compile(r"^\s*(question|open question)\s*:\s*(.+)$", re.IGNORECASE)
REJECTED = re.compile(r"^\s*(rejected|not adopted|superseded)\s*:\s*(.+)$", re.IGNORECASE)
FORMAT = re.compile(r"^\s*(?:log\s+line\s+format|line\s+format|format)\s*:\s*(.+)$",
                    re.IGNORECASE)
HTTP_ROUTE = re.compile(r"^\s*(GET|POST|PUT|PATCH|DELETE)\s+/\S*", re.IGNORECASE)
REQUIREMENT = re.compile(r"\b(MUST(?:\s+NOT)?|SHOULD|SHALL|REQUIRED)\b")
PROPOSAL = re.compile(r"\b(I think|maybe|perhaps|we could|should)\b", re.IGNORECASE)
OFFLINE = re.compile(r"\b(offline|no network|without network|disconnected)\b", re.IGNORECASE)
CLOUD = re.compile(r"\b(cloud|hosted|remote api|remote service)\b", re.IGNORECASE)
KIND_ORDER = {"goal": 0, "requirement": 1, "decision": 2, "contradiction": 3,
              "assumption": 4, "question": 5, "rejected": 6,
              "proposal": 7, "implementation_evidence": 8, "test_evidence": 9,
              "dependency_evidence": 10}


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _chunks(lines: list[str], start: int, end: int, max_chars: int,
            overlap: int = 2):
    """Yield (start_line, end_line, text) bounded chunks with small overlap."""
    index = start
    while index < end:
        chunk_start = index
        size = 0
        while index < end:
            size += len(lines[index]) + 1
            index += 1
            if size >= max_chars:
                break
        yield chunk_start + 1, index, "\n".join(lines[chunk_start:index])
        index = max(chunk_start + 1, index - overlap)


def _text_segments(path: Path, rel: str, text: str,
                   max_chars: int) -> list[dict]:
    lines = text.splitlines()
    if not lines:
        return [{"segment_id": f"{rel}#L1-0", "path": rel, "kind": "text",
                 "start_line": 1, "end_line": 0, "text": "",
                 "sha256": _sha("")}]
    heads = [i for i, line in enumerate(lines) if HEADING.match(line)]
    bounds = []
    if heads:
        if heads[0] != 0:
            bounds.append((0, heads[0]))
        for i, head in enumerate(heads):
            end = heads[i + 1] if i + 1 < len(heads) else len(lines)
            bounds.append((head, end))
    else:
        bounds = [(0, len(lines))]
    segments = []
    for start, end in bounds:
        for s, e, body in _chunks(lines, start, end, max_chars):
            segments.append({"segment_id": f"{rel}#L{s}-{e}", "path": rel,
                             "kind": "text", "start_line": s, "end_line": e,
                             "text": body, "sha256": _sha(body)})
    return segments


def _code_claims(path: Path, rel: str, text: str) -> tuple[list[dict], list[dict]]:
    claims, segments = [], []
    try:
        tree = ast.parse(text)
    except SyntaxError:
        segments.append({"segment_id": f"{rel}#module", "path": rel, "kind": "code",
                         "start_line": 1, "end_line": len(text.splitlines()),
                         "text": text[:6000], "sha256": _sha(text)})
        return claims, segments
    lines = text.splitlines()
    segments.append({"segment_id": f"{rel}#module", "path": rel, "kind": "code",
                     "start_line": 1, "end_line": len(lines),
                     "text": text[:6000], "sha256": _sha(text)})
    is_test = path.name.startswith("test_") or "tests" in path.parts
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            name = node.name
            if isinstance(node, ast.ClassDef):
                kind = "implementation_evidence"
                text_claim = f"class {name}"
            elif is_test and name.startswith("test_"):
                kind = "test_evidence"
                text_claim = f"test {name}"
            else:
                kind = "implementation_evidence"
                args = [a.arg for a in node.args.args] if hasattr(node, "args") else []
                text_claim = f"def {name}({', '.join(args)})"
            claims.append({"kind": kind, "text": text_claim,
                           "source_ref": f"{rel}:{node.lineno}",
                           "path": rel, "line": node.lineno,
                           "status": "observed_existing_code",
                           "confidence": "syntactic"})
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = ([alias.name for alias in node.names]
                     if isinstance(node, ast.Import) else [node.module or ""])
            claims.append({"kind": "dependency_evidence",
                           "text": "imports " + ", ".join(n for n in names if n),
                           "source_ref": f"{rel}:{node.lineno}", "path": rel,
                           "line": node.lineno, "status": "observed_existing_code",
                           "confidence": "syntactic"})
    return claims, segments


def _text_claims(segment: dict) -> list[dict]:
    claims = []
    start = segment["start_line"]
    in_fence = False
    fence_lines: list[str] = []
    fence_start = 0
    last_bullet = None
    for offset, line in enumerate(segment["text"].splitlines()):
        lineno = start + offset
        stripped = line.strip()
        if stripped.startswith("```"):
            last_bullet = None
            if not in_fence:
                in_fence = True
                fence_start = lineno
                fence_lines = [line]
            else:
                fence_lines.append(line)
                claims.append({"kind": "schema_evidence",
                               "text": "\n".join(fence_lines),
                               "source_ref": f"{segment['path']}:{fence_start}",
                               "path": segment["path"], "line": fence_start,
                               "status": "candidate",
                               "confidence": "explicit_block"})
                in_fence = False
                fence_lines = []
            continue
        if in_fence:
            fence_lines.append(line)
            continue
        if not stripped:
            last_bullet = None
            continue
        if last_bullet is not None:
            previous = last_bullet["text"].rstrip()
            wrapped = (previous.endswith((",", ";"))
                       and (stripped.startswith(("`", "("))
                            or stripped[:1].islower()))
            structural = bool(re.match(r"^(#|[-*]\s|\d+\.\s|```|\|)", stripped))
            if not structural and (line[:1].isspace() or wrapped):
                last_bullet["text"] = previous + " " + stripped
                continue
        last_bullet = None
        ref = f"{segment['path']}:{lineno}"
        match = GOAL.match(stripped)
        if match:
            claims.append({"kind": "goal", "text": match.group(2).strip(),
                           "source_ref": ref, "path": segment["path"],
                           "line": lineno, "status": "candidate",
                           "confidence": "explicit"})
            continue
        match = DECISION.match(stripped)
        if match:
            owner = "owner_decision" in segment["path"].lower()
            claims.append({"kind": "decision", "text": match.group(1).strip(),
                           "source_ref": ref, "path": segment["path"],
                           "line": lineno,
                           "status": "owner_approved" if owner else "proposed_decision",
                           "confidence": "explicit"})
            continue
        match = ASSUMPTION.match(stripped)
        if match:
            claims.append({"kind": "assumption", "text": match.group(1).strip(),
                           "source_ref": ref, "path": segment["path"],
                           "line": lineno, "status": "candidate",
                           "confidence": "explicit"})
            continue
        match = QUESTION.match(stripped)
        if match:
            claims.append({"kind": "question", "text": match.group(2).strip(),
                           "source_ref": ref, "path": segment["path"],
                           "line": lineno, "status": "open",
                           "confidence": "explicit"})
            continue
        match = REJECTED.match(stripped)
        if match:
            claims.append({"kind": "rejected", "text": match.group(2).strip(),
                           "source_ref": ref, "path": segment["path"],
                           "line": lineno, "status": "rejected",
                           "confidence": "explicit"})
            continue
        match = FORMAT.match(stripped)
        if match:
            claim = {"kind": "spec_detail", "text": stripped,
                     "source_ref": ref, "path": segment["path"],
                     "line": lineno, "status": "candidate",
                     "confidence": "explicit"}
            claims.append(claim)
            last_bullet = claim
            continue
        if HTTP_ROUTE.match(stripped):
            claim = {"kind": "spec_detail", "text": stripped,
                     "source_ref": ref, "path": segment["path"],
                     "line": lineno, "status": "candidate",
                     "confidence": "explicit"}
            claims.append(claim)
            last_bullet = claim
            continue
        if REQUIREMENT.search(stripped):
            claims.append({"kind": "requirement", "text": stripped,
                           "source_ref": ref, "path": segment["path"],
                           "line": lineno, "status": "candidate",
                           "confidence": "explicit"})
            continue
        inline = re.findall(r"`([^`]+)`", stripped)
        is_bullet = bool(re.match(r"^([-*]|\d+\.)\s+\S", stripped))
        if not is_bullet and any(("{" in span and "}" in span)
                                 or span.strip().startswith("--")
                                 for span in inline):
            claim = {"kind": "schema_evidence", "text": stripped,
                     "source_ref": ref, "path": segment["path"],
                     "line": lineno, "status": "candidate",
                     "confidence": "inline_code"}
            claims.append(claim)
            last_bullet = claim
            continue
        if stripped.endswith("?"):
            claims.append({"kind": "question", "text": stripped,
                           "source_ref": ref, "path": segment["path"],
                           "line": lineno, "status": "open",
                           "confidence": "explicit"})
        elif PROPOSAL.search(stripped):
            claims.append({"kind": "proposal", "text": stripped,
                           "source_ref": ref, "path": segment["path"],
                           "line": lineno, "status": "proposed",
                           "confidence": "hedged"})
        elif re.match(r"^([-*]|\d+\.)\s+\S", stripped):
            claim = {"kind": "spec_detail", "text": stripped,
                     "source_ref": ref, "path": segment["path"],
                     "line": lineno, "status": "candidate",
                     "confidence": "explicit"}
            claims.append(claim)
            last_bullet = claim
    return claims


def command_contracts(claims: list[dict]) -> list[dict]:
    """Extract CLI commands and whether their success prints output."""
    commands: dict[str, dict] = {}
    for claim in claims:
        if claim["kind"] not in ("spec_detail", "schema_evidence"):
            continue
        for line in claim["text"].splitlines():
            match = re.match(
                r"\s*python\s+-m\s+\S+(?:\s+--\S+\s+\S+)*\s+([a-z][\w-]*)",
                line, re.IGNORECASE)
            if not match:
                continue
            name = match.group(1)
            commands.setdefault(name, {
                "command": name, "requires_stdout": False,
                "details": [], "source_refs": claim["source_refs"]})
    for claim in claims:
        if claim["kind"] not in ("spec_detail", "schema_evidence"):
            continue
        text = claim["text"].strip()
        for name, contract in commands.items():
            if re.match(rf"^[-\*]\s+`?{re.escape(name)}\b", text, re.IGNORECASE):
                contract["details"].append(text)
                if re.search(r"\b(print|prints|stdout|outputs?)\b", text,
                             re.IGNORECASE):
                    contract["requires_stdout"] = True
    return [contract for contract in commands.values() if contract["details"]]


def analyze(intent: Path, *, max_segment_chars: int = 6000,
            max_segments: int = 5000,
            exclude_dirs: tuple[str, ...] = ()) -> dict:
    inv = inventory_mod.build(intent)
    segments: list[dict] = []
    claims: list[dict] = []
    failures: list[dict] = []
    truncated = False
    for item in inv["files"]:
        rel_parts = Path(item["path"]).parts
        if exclude_dirs and rel_parts and rel_parts[0] in exclude_dirs:
            continue
        if not item["supported"]:
            continue
        if len(segments) >= max_segments:
            truncated = True
            break
        path = Path(intent) / item["path"]
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            failures.append({"path": item["path"], "reason": str(exc)})
            continue
        if path.suffix.lower() == ".py":
            file_claims, file_segments = _code_claims(path, item["path"], text)
            claims.extend(file_claims)
        else:
            file_segments = _text_segments(path, item["path"], text,
                                           max_segment_chars)
            for segment in file_segments:
                claims.extend(_text_claims(segment))
        for segment in file_segments:
            if len(segments) >= max_segments:
                truncated = True
                break
            segments.append(segment)

    # Deterministic duplicate consolidation.
    grouped: dict[tuple[str, str], dict] = {}
    key_order = []
    for claim in claims:
        key = (claim["kind"], re.sub(r"\s+", " ", claim["text"].strip().lower()))
        if key not in grouped:
            grouped[key] = dict(claim)
            grouped[key]["source_refs"] = [claim["source_ref"]]
            key_order.append(key)
        else:
            grouped[key]["source_refs"].append(claim["source_ref"])
    unique = [grouped[key] for key in key_order]
    for index, claim in enumerate(unique, 1):
        claim["id"] = f"CLM-{index:05d}"
        if "source_refs" not in claim:
            claim["source_refs"] = [claim.get("source_ref")]
        claim["source_refs"] = list(dict.fromkeys(
            ref for ref in claim["source_refs"] if ref))
        claim.pop("source_ref", None)

    offline = [c for c in unique if OFFLINE.search(c["text"])]
    cloud = [c for c in unique if CLOUD.search(c["text"])]
    conflicts = []
    if offline and cloud:
        conflicts.append({
            "id": "CONFLICT-0001",
            "kind": "contradiction",
            "text": "one source requires offline/no-network operation while another "
                    "refers to a hosted or remote service",
            "source_refs": [offline[0]["source_refs"][0], cloud[0]["source_refs"][0]],
            "status": "unresolved",
        })

    ref_positions = set()
    for claim in unique:
        for ref in claim["source_refs"]:
            if ":" in ref:
                path, line = ref.rsplit(":", 1)
                try:
                    ref_positions.add((path, int(line)))
                except ValueError:
                    pass
    segments_with_claims = sum(
        1 for s in segments
        if any(s["path"] == path and s["start_line"] <= line <= s["end_line"]
               for path, line in ref_positions))
    by_kind: dict[str, int] = {}
    for claim in unique:
        by_kind[claim["kind"]] = by_kind.get(claim["kind"], 0) + 1
    coverage = {
        "schema_version": 1,
        "files_discovered": inv["totals"]["files"],
        "files_supported": inv["totals"]["supported"],
        "files_unsupported": inv["totals"]["unsupported"],
        "bytes_total": inv["totals"]["bytes"],
        "bytes_processed": inv["coverage"]["processed_bytes"],
        "segments": len(segments),
        "segments_truncated_at_limit": truncated,
        "extraction_failures": failures,
        "claims": len(unique),
        "claims_by_kind": by_kind,
        "segments_with_claims": segments_with_claims,
        "duplicate_claims_consolidated": len(claims) - len(unique),
        "conflicts": len(conflicts),
        "semantic_completeness": "UNKNOWN",
        "statement": ("file discovery/parsing coverage is measured; semantic "
                      "completeness of extraction is not claimed"),
    }
    return {"inventory": inv, "segments": segments, "claims": unique,
            "conflicts": conflicts, "coverage": coverage}


def synthesis_claims(corpus: dict, limit: int = 600) -> tuple[list[dict], int]:
    """Select provenance-bearing claims for the functional synthesis prompt."""
    ordered = sorted(corpus["claims"],
                     key=lambda c: (KIND_ORDER.get(c["kind"], 99), c["id"]))
    selected = ordered[:limit]
    omitted = max(0, len(ordered) - len(selected))
    return selected, omitted
