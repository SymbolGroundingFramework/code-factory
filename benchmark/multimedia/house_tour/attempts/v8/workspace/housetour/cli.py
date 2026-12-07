"""CLI entry point (IF-001)."""

import argparse
import os
import sys

from housetour import __version__
from housetour.assemble import (
    count_frames,
    verify_artifacts,
    write_build,
    write_report,
)
from housetour.blender import build_argv, run_blender, split_prefix
from housetour.classify import classify
from housetour.manifest import write_manifest
from housetour.scan import scan_photos
from housetour.scene import render_scene_script

EXIT_OK = 0
EXIT_USAGE = 2
EXIT_GATE = 3
EXIT_BLENDER = 4


def _build_parser():
    parser = argparse.ArgumentParser(
        prog="housetour",
        description="Classify house photos, generate a Blender scene, render an orbit tour.",
    )
    parser.add_argument("--photos", required=True, help="directory of house photos")
    parser.add_argument("--house", required=True, help="path to house.json (opaque)")
    parser.add_argument("--out", required=True, help="output directory")
    parser.add_argument(
        "--blender",
        default="blender",
        help="shell-style Blender command prefix (default: blender)",
    )
    parser.add_argument("--version", action="version", version="housetour %s" % __version__)
    return parser


def _usage_error(message):
    sys.stderr.write("housetour: error: %s\n" % message)
    return EXIT_USAGE


def main(argv=None):
    parser = _build_parser()
    args = parser.parse_args(argv)

    if not os.path.isdir(args.photos):
        return _usage_error("--photos is not a readable directory: %s" % args.photos)
    if not os.path.isfile(args.house) or not os.access(args.house, os.R_OK):
        return _usage_error("--house is not a readable file: %s" % args.house)

    try:
        os.makedirs(args.out, exist_ok=True)
    except OSError as exc:
        return _usage_error("cannot create --out directory: %s" % exc)

    filenames = scan_photos(args.photos)
    records = [classify(name) for name in filenames]
    write_manifest(args.out, records)

    gate_ok = any(rec["role"] == "exterior" for rec in records)
    if not gate_ok:
        sys.stderr.write(
            "housetour: gate failure: no exterior photo found in %s\n" % args.photos
        )
        write_report(args.out, records, gate_ok=False)
        return EXIT_GATE

    scene_py = render_scene_script(args.out, records, args.house)

    try:
        prefix = split_prefix(args.blender)
    except ValueError as exc:
        return _usage_error("cannot parse --blender: %s" % exc)
    if not prefix:
        return _usage_error("--blender resolved to an empty command")

    blender_argv = build_argv(prefix, scene_py, args.out)
    returncode = run_blender(blender_argv)
    if returncode != 0:
        sys.stderr.write(
            "housetour: Blender invocation failed with exit code %d\n" % returncode
        )
        write_report(args.out, records, gate_ok=True)
        return EXIT_BLENDER

    if not verify_artifacts(args.out):
        sys.stderr.write(
            "housetour: expected artifacts missing after Blender run "
            "(house.blend, tour.mp4, frames/frame_*.png)\n"
        )
        write_report(args.out, records, gate_ok=True)
        return EXIT_BLENDER

    frames = count_frames(args.out)
    write_build(args.out, frames)
    write_report(
        args.out,
        records,
        gate_ok=True,
        artifacts=["house.blend", "tour.mp4", "frames/ (%d frames)" % frames],
    )
    return EXIT_OK
