import json
from pathlib import Path

import pytest

from docinbox.mcp_server import learn_correction_tool, list_senders_tool, read_document_tool

ROOT = Path(__file__).resolve().parents[1]
pytest.importorskip("mcp")


def test_read_document_tool(tmp_path):
    catalogue = ROOT / "fixtures" / "catalogue.csv"
    docs = ROOT / "fixtures" / "documents"
    path = docs / "csv_1" / "csv_1.csv"
    store = tmp_path / "learn.json"
    out = json.loads(
        read_document_tool(str(path), str(catalogue), sender="csv.buyer@alpine.test", learn_store_path=str(store))
    )
    assert out["lines"]


def test_learn_and_list_senders(tmp_path):
    store = tmp_path / "learn.json"
    extracted = '{"lines":[{"source_code":{"value":"A-CODE-100"},"product_code":{"value":""}}]}'
    corrected = '{"lines":[{"product_code":{"value":"INT-100"}}]}'
    result = json.loads(learn_correction_tool("csv.buyer@alpine.test", extracted, corrected, str(store)))
    assert result["stored"] >= 1
    senders = json.loads(list_senders_tool(str(store)))
    assert "csv.buyer@alpine.test" in senders