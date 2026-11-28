"""Read UBL XML: Order, Invoice and DespatchAdvice."""

from lxml import etree

from .units import UNECE

LINE_TAGS = {
    "Order": ("OrderLine", "Quantity"),
    "Invoice": ("InvoiceLine", "InvoicedQuantity"),
    "DespatchAdvice": ("DespatchLine", "DeliveredQuantity"),
}
PARTY_TAGS = {
    "Order": "BuyerCustomerParty",
    "Invoice": "AccountingSupplierParty",
    "DespatchAdvice": "DespatchSupplierParty",
}


def _first(node, path):
    """Text of the first element at the path ({*} means any namespace)."""
    if node is None:
        return ""
    found = node.find(path)
    return (found.text or "").strip() if found is not None else ""


def _number(text):
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def parse_ubl(content):
    """Return a document dict from UBL bytes, or None if this is not a supported UBL file."""
    if isinstance(content, str):
        content = content.encode()
    try:
        root = etree.fromstring(content, etree.XMLParser(resolve_entities=False, no_network=True))
    except etree.XMLSyntaxError:
        return None
    kind_name = etree.QName(root).localname
    if kind_name not in LINE_TAGS:
        return None
    line_tag, qty_tag = LINE_TAGS[kind_name]
    party = root.find(f"{{*}}{PARTY_TAGS[kind_name]}/{{*}}Party")
    result = {
        "kind": ("dispatch" if kind_name == "DespatchAdvice" else "invoice" if kind_name == "Invoice" else "order"),
        "customer_name": _first(party, "{*}PartyName/{*}Name")
        or _first(party, "{*}PartyLegalEntity/{*}RegistrationName"),
        "customer_vat": "".join(ch for ch in _first(party, "{*}PartyTaxScheme/{*}CompanyID").upper() if ch.isalnum()),
        "customer_ref": _first(root, "{*}ID"),
        "from_xml": True,
        "lines": [],
    }
    for node in root.iter(f"{{*}}{line_tag}"):
        item_holder = node.find("{*}LineItem") if kind_name == "Order" else node
        if item_holder is None:
            continue
        qty_node = item_holder.find(f"{{*}}{qty_tag}")
        if qty_node is None and kind_name == "DespatchAdvice":
            qty_node = item_holder.find("{*}OutstandingQuantity")
        qty = _number((qty_node.text or "").strip()) if qty_node is not None else None
        if qty is None:
            continue
        item = item_holder.find("{*}Item")
        seller, buyer = (
            _first(item, "{*}SellersItemIdentification/{*}ID"),
            _first(item, "{*}BuyersItemIdentification/{*}ID"),
        )
        barcode = _first(item, "{*}StandardItemIdentification/{*}ID")
        serials = []
        if item is not None:
            for instance in item.iter("{*}ItemInstance"):
                serial = _first(instance, "{*}SerialID") or _first(instance, "{*}LotIdentification/{*}LotNumberID")
                if serial:
                    serials.append(serial)
        # In an order the customer's own code is the buyer's one; our code is the seller's one.
        codes = [value for value in (buyer, seller) if value]
        result["lines"].append(
            {
                "code": codes[0] if codes else "",
                "alt_codes": codes[1:],
                "barcode": barcode if barcode.isdigit() else "",
                "description": _first(item, "{*}Name") or _first(item, "{*}Description"),
                "qty": qty,
                "unit": UNECE.get(qty_node.get("unitCode", ""), (qty_node.get("unitCode") or "").lower())
                if qty_node is not None
                else "",
                "price": _number(
                    _first(node, "{*}Price/{*}PriceAmount") or _first(item_holder, "{*}Price/{*}PriceAmount")
                ),
                "serials": serials,
                "conf": 98,
            }
        )
    return result
