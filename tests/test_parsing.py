from pathlib import Path

import pytest

from docinbox.lib import reader, text_rows, ubl
from docinbox.lib.reader import STEP_STRUCTURED, STEP_PDF, STEP_TEXT

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "fixtures" / "documents"


@pytest.fixture(scope="module", autouse=True)
def _ensure_fixtures():
    if not DOCS.exists() or not any(DOCS.iterdir()):
        import subprocess
        subprocess.check_call(["python3", str(ROOT / "scripts" / "write_fixtures.py")])


def test_csv_structured_read():
    folder = DOCS / "csv_1"
    content = (folder / "csv_1.csv").read_bytes()
    result = reader.read_inputs([("csv_1.csv", content)], body_text="Customer: Alpine Retail\n")
    assert result["step"] == STEP_STRUCTURED
    assert result["lines"][0]["code"] == "A-CODE-100"


def test_text_step():
    text = (DOCS / "text_1" / "text_1.txt").read_text()
    result = reader.read_inputs([], body_text=text, kind_hint="order")
    assert result["step"] == STEP_TEXT
    assert result["lines"][0]["qty"] == 2.0


def test_pdf_step():
    path = DOCS / "pdf_1" / "pdf_1.pdf"
    result = reader.read_inputs([(path.name, path.read_bytes())], body_text="Order\n", kind_hint="order")
    assert result["step"] == STEP_PDF
    assert result["lines"]


def test_dispatch_serials():
    text = (
        "Dispatch Note No: DN-100\n"
        "2 pcs SER-300 Serial Sensor\n"
        "Serials: SN001, SN002\n"
    )
    result = text_rows.parse_text(text, "dispatch")
    assert result["lines"][0]["serials"] == ["SN001", "SN002"]


def test_ubl_order():
    xml = (DOCS / "ubl_1" / "ubl_1.xml").read_bytes()
    order = ubl.parse_ubl(xml)
    assert order["kind"] == "order"
    assert order["lines"][0]["code"] == "A-CODE-100"