"""Deterministic intent-corpus inventory for the code factory."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

SUPPORTED = {
    ".md": "text/markdown",
    ".markdown": "text/markdown",
    ".txt": "text/plain",
    ".json": "application/json",
    ".yaml": "application/yaml",
    ".yml": "application/yaml",
    ".csv": "text/csv",
    ".py": "text/x-python",
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(intent: Path) -> dict:
    intent = Path(intent).resolve()
    if not intent.is_dir():
        raise FileNotFoundError(f"intent directory not found: {intent}")
    files = []
    for path in sorted(intent.rglob("*"), key=lambda p: p.as_posix().casefold()):
        if not path.is_file() or path.is_symlink():
            if path.is_symlink():
                files.append({"path": path.relative_to(intent).as_posix(),
                              "sha256": sha256(path) if path.is_file() else None,
                              "size_bytes": 0, "media_type": "unsupported",
                              "supported": False, "reason": "symlink not followed",
                              "lines": None})
            continue
        rel = path.relative_to(intent).as_posix()
        size = path.stat().st_size
        media = SUPPORTED.get(path.suffix.lower())
        item = {"path": rel, "sha256": sha256(path), "size_bytes": size,
                "media_type": media or "application/octet-stream",
                "supported": False, "reason": None, "lines": None}
        if media is None:
            item["reason"] = f"unsupported extension {path.suffix or '(none)'}"
        else:
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                item["reason"] = "not valid UTF-8"
            else:
                item["supported"] = True
                item["lines"] = len(text.splitlines())
                item["text"] = text
        files.append(item)
    total = sum(item["size_bytes"] for item in files)
    processed = sum(item["size_bytes"] for item in files if item["supported"])
    omitted = [{"path": item["path"], "reason": item["reason"] or "not processed"}
               for item in files if not item["supported"]]
    return {
        "schema_version": 1,
        "intent_root": str(intent),
        "files": files,
        "totals": {"files": len(files),
                   "supported": sum(1 for f in files if f["supported"]),
                   "unsupported": sum(1 for f in files if not f["supported"]),
                   "bytes": total},
        "coverage": {
            "total_bytes": total,
            "processed_bytes": processed,
            "omitted_bytes": total - processed,
            "ratio": round(processed / total, 6) if total else 0.0,
            "complete": not omitted,
            "omitted": omitted,
        },
    }


def write(inventory: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(inventory, indent=2, sort_keys=True), encoding="utf-8")


def corpus_text(inventory: dict, limit_bytes: int = 150_000) -> str:
    """Concatenate supported sources with headings, bounded for a prompt."""
    chunks = []
    used = 0
    for item in inventory["files"]:
        if not item["supported"]:
            continue
        body = item.get("text", "")
        header = f"\n===== {item['path']} =====\n"
        piece = header + body
        if used + len(piece.encode("utf-8")) > limit_bytes:
            chunks.append(f"\n[corpus truncated at {limit_bytes} bytes]\n")
            break
        chunks.append(piece)
        used += len(piece.encode("utf-8"))
    return "".join(chunks)
