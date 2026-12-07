"""Output assembler (IF-008)."""

import glob
import json
import os


def count_frames(out_dir):
    """Count ``OUT/frames/frame_*.png`` files."""
    pattern = os.path.join(out_dir, "frames", "frame_*.png")
    return len(glob.glob(pattern))


def verify_artifacts(out_dir):
    """Return True iff house.blend, tour.mp4, and >=1 frame exist."""
    if not os.path.isfile(os.path.join(out_dir, "house.blend")):
        return False
    if not os.path.isfile(os.path.join(out_dir, "tour.mp4")):
        return False
    if count_frames(out_dir) < 1:
        return False
    return True


def write_build(out_dir, frames):
    """Write ``OUT/build.json`` with status/blend/video/frames."""
    payload = {
        "status": "built",
        "blend": "house.blend",
        "video": "tour.mp4",
        "frames": int(frames),
    }
    path = os.path.join(out_dir, "build.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)
        fh.write("\n")
    return path


def write_report(out_dir, records, gate_ok, artifacts=None):
    """Write ``OUT/report.md`` (content is OPEN-2; short human-readable summary)."""
    os.makedirs(out_dir, exist_ok=True)
    exterior = sum(1 for r in records if r.get("role") == "exterior")
    interior = sum(1 for r in records if r.get("role") == "interior")
    unknown = sum(1 for r in records if r.get("role") == "unknown")
    used = sum(1 for r in records if r.get("used") is True)

    lines = []
    lines.append("# housetour report")
    lines.append("")
    lines.append("## Scan")
    lines.append("")
    lines.append("- Photos scanned: %d" % len(records))
    lines.append("- Exterior: %d" % exterior)
    lines.append("- Interior: %d" % interior)
    lines.append("- Unknown: %d" % unknown)
    lines.append("- Used (exterior, not staged): %d" % used)
    lines.append("")
    lines.append("## Gate")
    lines.append("")
    lines.append("- Outcome: %s" % ("pass" if gate_ok else "fail"))
    lines.append("")
    if gate_ok and artifacts:
        lines.append("## Artifacts")
        lines.append("")
        for item in artifacts:
            lines.append("- %s" % item)
        lines.append("")
    lines.append("## Photos")
    lines.append("")
    for rec in records:
        lines.append(
            "- %s: role=%s staged=%s used=%s"
            % (rec.get("path"), rec.get("role"), rec.get("staged"), rec.get("used"))
        )
    lines.append("")

    path = os.path.join(out_dir, "report.md")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    return path
