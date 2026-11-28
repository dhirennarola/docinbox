"""Load a product catalogue and optional customer-specific code mappings from CSV."""

import csv
import io
from pathlib import Path

from .lib import matching


def _read_csv(path):
    text = Path(path).read_text(encoding="utf-8-sig")
    sample = text[:2000]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    return list(csv.DictReader(io.StringIO(text), dialect=dialect))


def _field(row, *names):
    for name in names:
        if row.get(name):
            return str(row[name]).strip()
        for key, value in row.items():
            if key and key.strip().lower() == name.lower() and value:
                return str(value).strip()
    return ""


def load_catalogue(path):
    """Return catalogue dict: by_code, by_barcode, by_id, index, products list."""
    products = []
    for index, row in enumerate(_read_csv(path)):
        code = _field(row, "code", "sku", "default_code")
        barcode = _field(row, "barcode", "ean", "gtin")
        name = _field(row, "name", "description", "product")
        if not code and not name:
            continue
        products.append({"id": index + 1, "code": code, "barcode": barcode, "name": name or code})
    by_code: dict[str, list] = {}
    by_barcode: dict[str, dict] = {}
    by_id: dict[int, dict] = {}
    for product in products:
        by_id[product["id"]] = product
        if product["code"]:
            by_code.setdefault(matching.norm_key(product["code"]), []).append(product)
        if product["barcode"]:
            by_barcode[product["barcode"]] = product
    index = matching.build_index([{"id": p["id"], "name": p["name"]} for p in products])
    return {"products": products, "by_code": by_code, "by_barcode": by_barcode, "by_id": by_id, "index": index}


def load_customer_codes(path):
    """Map (sender email, norm customer code) -> catalogue product id.

    CSV columns: sender, customer_code, catalogue_code (names are flexible).
    """
    mapped: dict[str, dict[str, str]] = {}
    if not path:
        return mapped
    for row in _read_csv(path):
        sender = _field(row, "sender", "email").lower()
        customer_code = _field(row, "customer_code", "buyer_code", "their_code")
        catalogue_code = _field(row, "catalogue_code", "code", "our_code")
        if not customer_code or not catalogue_code:
            continue
        key = matching.norm_key(customer_code)
        mapped.setdefault(sender, {})[key] = catalogue_code
    return mapped
