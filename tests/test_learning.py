import json
from pathlib import Path

from docinbox.learn import LearnStore


def test_learn_and_list(tmp_path):
    store_path = tmp_path / "learned.json"
    store = LearnStore(store_path)
    extracted = {
        "party": {"name": {"value": "Unknown"}},
        "lines": [{"source_code": {"value": "X-1"}, "description": {"value": "Thing"}, "product_code": {"value": ""}}],
    }
    corrected = {
        "party": {"name": {"value": "Alpine Retail"}},
        "lines": [{"product_code": {"value": "INT-100"}, "quantity": {"value": 5}}],
    }
    count = store.learn_from_correction("text.buyer@alpine.test", extracted, corrected)
    assert count >= 2
    assert "text.buyer@alpine.test" in store.list_senders()
    data = json.loads(store_path.read_text())
    assert data["senders"]["text.buyer@alpine.test"]["rules"]["product"]