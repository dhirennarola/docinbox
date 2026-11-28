#!/usr/bin/env python3
"""Write fixtures/messy/* text files from tests/messy_fixtures_data.py."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))

import json

from messy_fixtures_data import all_messy_fixtures, materialize_messy_fixtures

OUT = ROOT / "fixtures" / "messy"


def main():
    materialize_messy_fixtures(OUT)
    for fixture in all_messy_fixtures():
        folder = OUT / fixture["name"]
        meta = {
            "name": fixture["name"],
            "kind": fixture["kind"],
            "sender": fixture["sender"],
            "expected": fixture["expected"],
        }
        (folder / "expected.json").write_text(
            json.dumps(meta, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    print(f"Wrote {len(all_messy_fixtures())} messy fixtures under {OUT}")


if __name__ == "__main__":
    main()
