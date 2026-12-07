"""Contract-derived semantic oracle for document converters.

The factory's generated tests verify that a conversion exits 0 and writes a file.
They do not verify that the output *means* what the input said, which is why a
swallowed table cell and injected spaces pass every generated test.

This module derives the oracle from the contract instead of asking a model to
write more tests: build a fixture whose content is known, convert it, decode the
output with an independent reader, and compare the recovered text with the source
text. The decoder lives here, not in the artefact, so the comparison cannot agree
with the implementation by construction.

Qualification status is recorded in results/ORACLE-QUALIFICATION.json: it must
reject a known-bad artifact and accept a known-good one before it may be used as a
gate.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

SKIP_DESTINATIONS = {
    "fonttbl", "colortbl", "stylesheet", "info", "pict", "fldinst", "header",
    "footer", "listtable", "listoverridetable", "rsidtbl", "generator",
    "xmlnstbl", "themedata", "colorschememapping", "datastore",
    "latentstyles", "mmathPr", "listtext",
}


def decode_rtf(source: str) -> str:
    """Recover plain text from RTF: groups, escapes, \\uN, \\par, \\cell, \\row."""
    out: list[str] = []
    stack = [{"skip": False}]
    i, n = 0, len(source)
    while i < n:
        char = source[i]
        if char == "{":
            stack.append(dict(stack[-1]))
            i += 1
            continue
        if char == "}":
            if len(stack) > 1:
                stack.pop()
            i += 1
            continue
        if char == "\\":
            nxt = source[i + 1] if i + 1 < n else ""
            if nxt in "\\{}":
                if not stack[-1]["skip"]:
                    out.append(nxt)
                i += 2
                continue
            if nxt == "'":
                if not stack[-1]["skip"]:
                    try:
                        out.append(chr(int(source[i + 2:i + 4], 16)))
                    except ValueError:
                        pass
                i += 4
                continue
            if nxt == "u":
                match = re.match(r"\\u(-?\d+)\s?", source[i:])
                if match:
                    value = int(match.group(1))
                    if value < 0:
                        value += 65536
                    if not stack[-1]["skip"]:
                        out.append(chr(value))
                    i += match.end()
                    # one fallback character follows, if present
                    if i < n and source[i] not in "{}":
                        i += 1
                    continue
            if nxt == "*":
                stack[-1]["skip"] = True
                i += 2
                continue
            match = re.match(r"\\([a-zA-Z]+)(-?\d+)? ?", source[i:])
            if not match:
                i += 2
                continue
            word = match.group(1)
            i += match.end()
            if word in SKIP_DESTINATIONS:
                stack[-1]["skip"] = True
                continue
            if stack[-1]["skip"]:
                continue
            if word in ("par", "line", "row"):
                out.append("\n")
            elif word in ("cell", "tab"):
                out.append("\t")
            continue
        if char in "\r\n":
            i += 1
            continue
        if not stack[-1]["skip"]:
            out.append(char)
        i += 1
    text = "".join(out)
    try:
        # recombine UTF-16 surrogate pairs emitted as two \uN escapes
        text = text.encode("utf-16", "surrogatepass").decode("utf-16")
    except (UnicodeEncodeError, UnicodeDecodeError):
        pass
    return text


def build_fixture(path: Path) -> dict:
    """A document whose content is known: paragraphs, a table, and non-ASCII."""
    import docx

    document = docx.Document()
    document.add_paragraph("alpha bravo charlie")
    table = document.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "cell left"
    table.cell(0, 1).text = "cell right"
    document.add_paragraph("delta echo foxtrot")
    document.add_paragraph("Caf\u00e9 \u4e2d\u6587")
    document.save(str(path))
    return {
        "paragraphs": ["alpha bravo charlie", "delta echo foxtrot",
                       "Caf\u00e9 \u4e2d\u6587"],
        "cells": ["cell left", "cell right"],
    }


def normalise(texts: list[str]) -> str:
    joined = " ".join(texts)
    return re.sub(r"\s+", " ", joined).strip()


def check(app_root: Path, timeout: int = 120) -> dict:
    """Convert one fixture and compare the recovered text with the source."""
    root = Path(app_root)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        fixture = work / "fixture.docx"
        expected = build_fixture(fixture)
        out = work / "fixture.rtf"
        result = subprocess.run(
            [sys.executable, "-m", "docx2rtf", str(fixture), "-o", str(out)],
            cwd=str(root), capture_output=True, text=True, timeout=timeout,
            env={**__import__("os").environ, "PYTHONPATH": str(root),
                 "PYTHONDONTWRITEBYTECODE": "1"})
        if result.returncode != 0 or not out.is_file():
            return {"ok": False, "reason": "conversion failed",
                    "exit": result.returncode,
                    "stderr": (result.stderr or "")[-400:]}
        raw = out.read_bytes()
        try:
            decoded = decode_rtf(raw.decode("ascii"))
        except UnicodeDecodeError:
            return {"ok": False, "reason": "output is not pure ASCII"}
        want = normalise(expected["paragraphs"] + expected["cells"])
        got = re.sub(r"\s+", " ", decoded).strip()
        missing = [item for item in expected["paragraphs"] + expected["cells"]
                   if re.sub(r"\s+", " ", item) not in got]
        return {"ok": not missing, "missing": missing,
                "expected": want, "recovered": got[:400],
                "bytes": len(raw)}
