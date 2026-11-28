"""Unit words found on orders and how many single units each one means."""

import re

# Words that mean "one single piece".
SINGLE = {"", "x", "×", "pc", "pcs", "piece", "pieces", "unit", "units", "ea", "each", "nos", "no", "c62"}
# Words with a fixed, well known size.
MULTIPLES = {"dozen": 12, "doz": 12, "dz": 12, "dzn": 12, "pair": 2, "pairs": 2, "pr": 2, "gross": 144, "gr": 144}
# Words that are packs of an unknown size: a person has to say how many pieces.
PACKS = {
    "box",
    "boxes",
    "bx",
    "carton",
    "cartons",
    "ctn",
    "ctns",
    "case",
    "cases",
    "pack",
    "packs",
    "pk",
    "pallet",
    "pallets",
    "bag",
    "bags",
}
# UN/ECE unit codes used in UBL files.
UNECE = {
    "C62": "units",
    "EA": "units",
    "NAR": "units",
    "DZN": "dozen",
    "PR": "pair",
    "XBX": "box",
    "XCT": "carton",
    "XPK": "pack",
}

UNIT_WORDS = sorted(set(SINGLE) | set(MULTIPLES) | PACKS, key=len, reverse=True)
UNIT_RE = r"(?:" + "|".join(re.escape(w) for w in UNIT_WORDS if w) + r")"


def clean_unit(text):
    return re.sub(r"[^a-z0-9×]", "", (text or "").lower())


def unit_kind(text):
    """Return ("single", 1), ("multiple", n) or ("pack", None) for a unit word."""
    word = clean_unit(text)
    if word in SINGLE:
        return "single", 1
    if word in MULTIPLES:
        return "multiple", MULTIPLES[word]
    if word in PACKS:
        return "pack", None
    return "other", None
