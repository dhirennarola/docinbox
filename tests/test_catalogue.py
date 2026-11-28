from pathlib import Path

from docinbox.catalogue import load_catalogue, load_customer_codes

ROOT = Path(__file__).resolve().parents[1]


def test_load_customer_codes(tmp_path):
    path = tmp_path / "codes.csv"
    path.write_text(
        "sender,customer_code,catalogue_code\na@test,x-code,INT-100\n",
        encoding="utf-8",
    )
    mapped = load_customer_codes(path)
    assert mapped["a@test"]["xcode"] == "INT-100"


def test_load_catalogue_tsv(tmp_path):
    path = tmp_path / "cat.tsv"
    path.write_text("code\tbarcode\tname\nSKU-1\t123\tWidget\n", encoding="utf-8")
    cat = load_catalogue(path)
    assert cat["by_barcode"]["123"]["code"] == "SKU-1"
