from pathlib import Path

import pytest

from docinbox.learn import LearnStore
from docinbox.pipeline import process

ROOT = Path(__file__).resolve().parents[1]
CATALOGUE = ROOT / "fixtures" / "catalogue.csv"
DOCS = ROOT / "fixtures" / "documents"


def test_process_schema_fields(tmp_path):
    path = DOCS / "csv_2" / "csv_2.csv"
    store = LearnStore(tmp_path / "l.json")
    doc = process(
        path, CATALOGUE, sender="csv.buyer@alpine.test", learn_store=store, body_text="Customer: Alpine Retail\n"
    )
    assert doc["document_type"] == "customer_order"
    line = doc["lines"][0]
    assert "confidence" in line["quantity"]
    assert "reason" in line["product_code"]
    assert "check_ok" in doc["totals"]


def test_accuracy_snapshot():
    import tempfile

    from fixtures_data import all_fixtures

    from docinbox.accuracy import apply_one_correction_per_sender, score_all

    fixtures = all_fixtures()
    with tempfile.TemporaryDirectory() as tmp:
        before_store = LearnStore(Path(tmp) / "b.json")
        before = score_all(fixtures, CATALOGUE, DOCS, before_store)
        after_store = LearnStore(Path(tmp) / "a.json")
        apply_one_correction_per_sender(fixtures, CATALOGUE, DOCS, after_store)
        after = score_all(fixtures, CATALOGUE, DOCS, after_store)
    assert before["total"] == 270
    assert before["rate"] == pytest.approx(85.2, abs=0.5)
    assert after["rate"] == pytest.approx(99.6, abs=0.5)


def test_read_path_size_limit(tmp_path):
    from docinbox.pipeline import MAX_FILE_BYTES, read_path

    big = tmp_path / "big.bin"
    big.write_bytes(b"x" * (MAX_FILE_BYTES + 1))
    with pytest.raises(ValueError, match="too large"):
        read_path(big)
