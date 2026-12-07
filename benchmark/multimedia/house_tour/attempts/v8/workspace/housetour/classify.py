"""Filename-based photo classification (IF-003)."""

EXTERIOR_KEYWORDS = (
    "front",
    "back",
    "yard",
    "carport",
    "drone",
    "shed",
    "porch",
    "garden",
    "house",
    "exterior",
)

INTERIOR_KEYWORDS = (
    "kitchen",
    "living",
    "bed",
    "bath",
    "laundry",
    "office",
    "room",
    "interior",
)


def classify(filename):
    """Classify a bare filename into a classification record.

    Matching is substring containment on the lowercased filename (including
    extension). Exterior keywords take precedence over interior keywords.
    """
    lowered = filename.lower()
    staged = "staged" in lowered

    if any(keyword in lowered for keyword in EXTERIOR_KEYWORDS):
        role = "exterior"
    elif any(keyword in lowered for keyword in INTERIOR_KEYWORDS):
        role = "interior"
    else:
        role = "unknown"

    used = role == "exterior" and not staged
    return {
        "path": filename,
        "role": role,
        "staged": staged,
        "used": used,
    }
