"""Manifest writer (IF-004)."""

import json
import os


def write_manifest(out_dir, records):
    """Write ``OUT/manifest.json`` as ``{"photos": [...]}`` in given order."""
    os.makedirs(out_dir, exist_ok=True)
    payload = {"photos": list(records)}
    path = os.path.join(out_dir, "manifest.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)
        fh.write("\n")
    return path
