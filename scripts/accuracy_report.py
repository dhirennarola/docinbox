#!/usr/bin/env python3
"""Print per-field accuracy on all fixtures before and after one correction per sender."""

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

from fixtures_data import all_fixtures

from docinbox.accuracy import apply_one_correction_per_sender, score_all
from docinbox.learn import LearnStore

CATALOGUE = ROOT / "fixtures" / "catalogue.csv"
DOCS = ROOT / "fixtures" / "documents"


def main():
    fixtures = all_fixtures()
    with tempfile.TemporaryDirectory() as tmp:
        store_before = LearnStore(Path(tmp) / "before.json")
        before = score_all(fixtures, CATALOGUE, DOCS, store_before)
        store_after = LearnStore(Path(tmp) / "after.json")
        apply_one_correction_per_sender(fixtures, CATALOGUE, DOCS, store_after)
        after = score_all(fixtures, CATALOGUE, DOCS, store_after)
    print("=== Before learning ===")
    print(f"Overall: {before['hits']}/{before['total']} = {before['rate']}%")
    for layout, data in before["by_layout"].items():
        print(f"  {layout}: {data['hits']}/{data['total']} = {data['rate']}%")
    print("=== After one correction per sender ===")
    print(f"Overall: {after['hits']}/{after['total']} = {after['rate']}%")
    for layout, data in after["by_layout"].items():
        print(f"  {layout}: {data['hits']}/{data['total']} = {data['rate']}%")


if __name__ == "__main__":
    main()
