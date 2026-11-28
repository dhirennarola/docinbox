from pathlib import Path

from docinbox.catalogue import load_catalogue
from docinbox.learn import LearnStore
from docinbox.matcher import match_line

ROOT = Path(__file__).resolve().parents[1]
CATALOGUE = load_catalogue(ROOT / "fixtures" / "catalogue.csv")


def test_catalogue_code_match():
    line = {"code": "SER-300", "description": "Serial Sensor", "qty": 1, "unit": "pcs", "conf": 90}
    matched = match_line(line, CATALOGUE, {}, None, LearnStore("/tmp/docinbox-test-learn-empty.json"))
    assert matched["catalogue_code"] == "SER-300"
    assert matched["match_confidence"] >= 95


def test_fuzzy_name_match():
    line = {"code": "", "description": "Blue Widget", "qty": 1, "unit": "pcs", "conf": 75}
    matched = match_line(line, CATALOGUE, {}, None, LearnStore("/tmp/docinbox-test-learn-empty2.json"))
    assert matched["catalogue_code"] == "INT-100"


def test_learned_rule():
    store = LearnStore("/tmp/docinbox-test-learn-rule.json")
    store.learn_from_correction(
        "buyer@test",
        {"lines": [{"source_code": {"value": "A-CODE-100"}, "description": {"value": "Item"}}]},
        {"lines": [{"product_code": {"value": "INT-100"}}]},
    )
    line = {"code": "A-CODE-100", "description": "Item 7731", "qty": 2, "unit": "pcs", "conf": 90}
    matched = match_line(line, CATALOGUE, {}, "buyer@test", store)
    assert matched["catalogue_code"] == "INT-100"
    assert matched["match_confidence"] == 98
