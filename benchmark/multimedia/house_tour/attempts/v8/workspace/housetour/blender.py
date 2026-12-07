"""Blender launcher (IF-007)."""

import shlex
import subprocess


def split_prefix(cmd):
    """Split a shell-style command prefix with POSIX shlex rules."""
    return shlex.split(cmd, posix=True)


def build_argv(prefix, scene_py, out_dir):
    """Return ``prefix + ['-b','--factory-startup','--python',scene_py,'--',out_dir]``."""
    return list(prefix) + [
        "-b",
        "--factory-startup",
        "--python",
        str(scene_py),
        "--",
        str(out_dir),
    ]


def run_blender(argv):
    """Run Blender headless; return the subprocess return code.

    A missing executable (``FileNotFoundError``) or other OS-level launch
    failure is reported as a nonzero return code so the CLI maps it to the
    Blender-failure exit code rather than crashing with a traceback.
    """
    try:
        completed = subprocess.run(argv, check=False)
    except OSError:
        return 1
    return completed.returncode
