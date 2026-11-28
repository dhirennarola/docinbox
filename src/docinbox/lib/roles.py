"""Find what a table column is (code, description, quantity ...) from its heading."""

import re

from .normalize import parse_amount

ROLE_WORDS = {
    "code": {
        "code",
        "item code",
        "sku",
        "part no",
        "part number",
        "part",
        "item",
        "item no",
        "item number",
        "article",
        "article no",
        "product code",
        "your ref",
        "customer code",
        "material",
        "ref",
        "reference",
        "cat no",
        "stock code",
        "sellers id",
        "buyers id",
    },
    "description": {
        "description",
        "desc",
        "product",
        "name",
        "item description",
        "details",
        "title",
        "goods",
        "product name",
        "product description",
    },
    "qty": {
        "qty",
        "quantity",
        "qty ordered",
        "ordered",
        "order qty",
        "quantity ordered",
        "qty shipped",
        "shipped",
        "qty delivered",
        "delivered",
        "pcs",
        "units",
    },
    "unit": {"unit", "uom", "unit of measure", "um", "unit type"},
    "price": {"price", "unit price", "rate", "unit cost", "cost", "price each", "net price", "price ea"},
    "total": {"total", "amount", "line total", "net amount", "ext price", "extended", "line amount", "value"},
    "serial": {
        "serial",
        "serial no",
        "serial number",
        "serial numbers",
        "serials",
        "sn",
        "s/n",
        "serial nos",
        "imei",
        "lot",
        "lot no",
        "lot number",
        "batch",
        "batch no",
    },
    "barcode": {"barcode", "ean", "gtin", "upc", "ean13"},
}


def _clean(cell):
    return re.sub(r"[^a-z0-9/ ]", " ", str(cell or "").lower()).strip()


def role_of(cell):
    """Return the role of one heading cell, or None."""
    text = re.sub(r"\s+", " ", _clean(cell))
    if not text:
        return None
    for role, words in ROLE_WORDS.items():
        if text in words:
            return role
    for needle, role in (
        ("serial", "serial"),
        ("barcode", "barcode"),
        ("price", "price"),
        ("qty", "qty"),
        ("quantity", "qty"),
        ("total", "total"),
        ("amount", "total"),
        ("desc", "description"),
        ("code", "code"),
        ("sku", "code"),
    ):
        if needle in text:
            return role
    return None


def header_roles(cells):
    """Return the list of roles for a row of cells if the row looks like a table heading, else None.
    A heading has at least two roles and one of them is a quantity or a description."""
    roles = [role_of(cell) for cell in cells]
    found = {role for role in roles if role}
    if len(found) >= 2 and found & {"qty", "description"} and sum(1 for role in roles if role) >= len(cells) - 1:
        return roles
    return None


def split_serials(text):
    """Split a list of serial or lot numbers written with commas, semicolons or spaces."""
    tokens = re.split(r"[,;\s]+", text or "")
    return [token for token in tokens if len(token) >= 3 and any(c.isdigit() for c in token)]


def line_from_cells(cells, roles):
    values = {}
    for role, cell in zip(roles, cells, strict=False):
        if role and cell and role not in values:
            values[role] = cell
    if not values or not (values.get("code") or values.get("description") or values.get("barcode")):
        return None
    qty = parse_amount(values["qty"]) if values.get("qty") else None
    if qty is None:
        return None
    unit_text = values.get("unit", "")
    if not unit_text and values.get("qty"):
        match = re.search(r"[A-Za-z]+$", values["qty"])
        unit_text = match.group() if match else ""
    return {
        "code": values.get("code", ""),
        "alt_codes": [],
        "barcode": re.sub(r"\D", "", values.get("barcode", "")),
        "description": values.get("description", ""),
        "qty": qty,
        "unit": unit_text.lower(),
        "price": parse_amount(values["price"]) if values.get("price") else None,
        "serials": split_serials(values.get("serial", "")),
        "conf": 97,
    }
