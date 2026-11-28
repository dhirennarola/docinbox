import asyncio
import json
import sys
from pathlib import Path

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from docinbox.mcp_server import learn_correction_tool, list_senders_tool, read_document_tool

ROOT = Path(__file__).resolve().parents[1]
pytest.importorskip("mcp")


def test_read_document_tool_missing_files(tmp_path):
    catalogue = ROOT / "fixtures" / "catalogue.csv"
    out = json.loads(read_document_tool("/no/such/file", str(catalogue)))
    assert "error" in out
    out2 = json.loads(read_document_tool(str(tmp_path / "x.txt"), str(tmp_path / "no-catalogue.csv")))
    assert "error" in out2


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


async def _stdio_round_trip(learn_store: Path, doc: Path, catalogue: Path) -> dict:
    params = StdioServerParameters(command=sys.executable, args=["-m", "docinbox.mcp_server"])
    async with stdio_client(params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            tools = await session.list_tools()
            names = {t.name for t in tools.tools}
            assert names == {"read_document", "learn_correction", "list_senders"}
            await session.call_tool("list_senders", {"learn_store_path": str(learn_store)})
            result = await session.call_tool(
                "read_document",
                {
                    "file_path": str(doc),
                    "catalogue_path": str(catalogue),
                    "sender": "csv.buyer@alpine.test",
                    "learn_store_path": str(learn_store),
                },
            )
            return json.loads(result.content[0].text)


def test_mcp_stdio_tools(tmp_path):
    catalogue = ROOT / "fixtures" / "catalogue.csv"
    doc = ROOT / "fixtures" / "documents" / "csv_1" / "csv_1.csv"
    store = tmp_path / "learn.json"
    payload = asyncio.run(_stdio_round_trip(store, doc, catalogue))
    assert payload["lines"]
