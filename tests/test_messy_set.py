import tempfile
from pathlib import Path

from messy_fixtures_data import all_messy_fixtures, materialize_messy_fixtures

from docinbox.accuracy import score_all
from docinbox.learn import LearnStore

ROOT = Path(__file__).resolve().parents[1]
CATALOGUE = ROOT / "fixtures" / "catalogue.csv"


def test_messy_fixture_count():
    assert len(all_messy_fixtures()) == 30


def test_messy_rules_baseline():
    with tempfile.TemporaryDirectory() as tmp:
        docs = Path(tmp) / "messy"
        materialize_messy_fixtures(docs)
        store = LearnStore(Path(tmp) / "learn.json")
        fixtures = all_messy_fixtures()
        result = score_all(fixtures, CATALOGUE, docs, store)
        assert result["total"] > 0
        assert result["rate"] < 75.0
