"""Non-recursive photo scanning (IF-002)."""

import os

IMAGE_SUFFIXES = frozenset({".jpg", ".jpeg", ".png"})


def scan_photos(photos_dir):
    """Return sorted bare filenames of top-level image files in ``photos_dir``.

    Non-recursive: only direct entries of the directory are considered.
    Directories (even ones named like images) are excluded. Sorting is by
    filename in byte order for determinism.
    """
    names = []
    for name in os.listdir(photos_dir):
        full = os.path.join(photos_dir, name)
        if not os.path.isfile(full):
            continue
        suffix = os.path.splitext(name)[1].lower()
        if suffix in IMAGE_SUFFIXES:
            names.append(name)
    names.sort()
    return names
