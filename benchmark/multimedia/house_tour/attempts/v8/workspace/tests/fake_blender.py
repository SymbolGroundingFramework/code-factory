#!/usr/bin/env python3
"""Fake Blender stub for the housetour acceptance harness.

Receives argv ending in ``-b --factory-startup --python <scene.py> -- <out_dir>``,
records its argv to ``<out_dir>/.fake_blender_argv.json``, writes house.blend,
tour.mp4, and 3 frames/frame_*.png, then exits 0.
"""
import json
import os
import sys

FRAME_COUNT = 3


def main(argv):
    if "--" not in argv:
        sys.stderr.write("fake_blender: missing '--' separator\n")
        return 2
    sep = argv.index("--")
    tail = argv[sep + 1:]
    if not tail:
        sys.stderr.write("fake_blender: missing out_dir after '--'\n")
        return 2
    out_dir = tail[0]
    os.makedirs(out_dir, exist_ok=True)

    with open(os.path.join(out_dir, ".fake_blender_argv.json"), "w", encoding="utf-8") as fh:
        json.dump(list(argv), fh)

    with open(os.path.join(out_dir, "house.blend"), "wb") as fh:
        fh.write(b"FAKEBLEND")
    with open(os.path.join(out_dir, "tour.mp4"), "wb") as fh:
        fh.write(b"FAKEMP4")
    frames_dir = os.path.join(out_dir, "frames")
    os.makedirs(frames_dir, exist_ok=True)
    for i in range(1, FRAME_COUNT + 1):
        with open(os.path.join(frames_dir, "frame_%04d.png" % i), "wb") as fh:
            fh.write(b"FAKEPNG")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
