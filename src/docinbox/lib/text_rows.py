"""Read orders and dispatch notes from plain text: email bodies and PDF text layers."""

import re

from . import roles as roles_lib
from .normalize import find_vats, parse_amount
from .units import UNIT_RE

DISPATCH_WORDS = re.compile(
    r"dispatch note|despatch|packing (?:slip|list)|delivery note|advance ship|goods receipt|shipping notice", re.I
)
INVOICE_WORDS = re.compile(r"tax invoice|supplier invoice|purchase invoice|vendor invoice|invoice no", re.I)
SERIAL_LINE = re.compile(
    r"^\s*(?:s/?n|serials?(?:\s*(?:nos?\.?|numbers?))?|lot(?:\s*(?:no\.?|number))?|batch)\s*[:#\-]\s*(.+)$", re.I
)
STOP_LINE = re.compile(
    r"^\s*(?:sub\s?total|total|grand total|vat\b|tax\b|notes?\b|thank|regards|payment|terms|signature|received by)",
    re.I,
)
NOT_ITEM = re.compile(
    r"^\W*(?:tel|phone|mobile|fax|date|po|p\.o|order|ref|reference|vat|total|subtotal|delivery|deliver|invoice|account|acc|customer|"
    r"ship|bill|address|postcode|page|your|our|dated|due|ext|dispatch|supplier|vendor|from|to|cc|subject|sent)\b",
    re.I,
)
SPLIT_CELLS = re.compile(r"\s{2,}|\t|\s*\|\s*")

ORDER_REF = re.compile(
    r"(?:\bP\.?O\.?|purchase order|order)\s*(?:no\.?|number|num|ref|reference|#)?\s*[:#]?\s*([A-Z0-9][A-Z0-9\-/_.]{2,})",
    re.I,
)
DISPATCH_REF = re.compile(
    r"(?:dispatch note|despatch note|delivery note|packing slip|packing list|\bDN\b|\bASN\b)\s*(?:no\.?|number|num|ref|#)?\s*[:#]?\s*([A-Z0-9][A-Z0-9\-/_.]{2,})",
    re.I,
)
INVOICE_REF = re.compile(
    r"(?:tax invoice|supplier invoice|purchase invoice|vendor invoice|invoice)\s*(?:no\.?|number|num|ref|#)?\s*[:#]?\s*([A-Z0-9][A-Z0-9\-/_.]{2,})",
    re.I,
)
PARTY = re.compile(
    r"^\W*(?:customer|bill to|buyer|client|ordered by|sold to|company|supplier|vendor|shipper|from)\s*[:\-]\s*(.+?)\s*$",
    re.I | re.M,
)
PRICE_AT = re.compile(
    r"(?:@|\bat\b|\bprice\b\s*[:=]?|\bfor\b)\s*(?:[$€£₹]|NZD|USD|EUR|GBP)?\s*(\d+(?:[.,]\d{1,2})?)\s*(?:each|ea|per\s+\w+|/\s?\w+)?",
    re.I,
)
PRICE_PAREN = re.compile(r"\(\s*(?:[$€£₹])?\s*(\d+(?:[.,]\d{1,2})?)\s*(?:each|ea|/\s?\w+)?\s*\)", re.I)

QTY_FIRST = re.compile(
    rf"^[\s\-*•>\d.)]*?(?P<qty>\d+(?:[.,]\d+)?)\s*(?P<unit>{UNIT_RE})?\b\s*(?:of\s+)?(?P<rest>[^\d\s(@].*)$", re.I
)
QTY_LAST = re.compile(
    rf"^[\s\-*•>]*(?P<rest>.+?)\s*(?:[:\-–]|\bx\b|×|\bqty\b\s*[:\-]?|\bquantity\b\s*[:\-]?)\s*(?P<qty>\d+(?:[.,]\d+)?)\s*(?P<unit>{UNIT_RE})?\.?\s*$",
    re.I,
)


def split_serials(text):
    return roles_lib.split_serials(text)


def detect_kind(text):
    text = text or ""
    if DISPATCH_WORDS.search(text):
        return "dispatch"
    if INVOICE_WORDS.search(text):
        return "invoice"
    return "order"


def extract_header_fields(text, kind=None):
    """Read customer or supplier name, order or dispatch number and tax numbers from the text."""
    kind = kind or detect_kind(text)
    found = {"kind": kind, "customer_name": "", "customer_vat": "", "customer_ref": ""}
    patterns: tuple[re.Pattern[str], ...]
    if kind == "dispatch":
        patterns = (DISPATCH_REF, ORDER_REF)
    elif kind == "invoice":
        patterns = (INVOICE_REF, ORDER_REF)
    else:
        patterns = (ORDER_REF,)
    for pattern in patterns:
        for match in pattern.finditer(text or ""):
            if any(c.isdigit() for c in match.group(1)):
                found["customer_ref"] = match.group(1).rstrip(".-,")
                break
        if found["customer_ref"]:
            break
    party = PARTY.search(text or "")
    if party:
        found["customer_name"] = party.group(1).strip()
    vats = find_vats(text or "")
    if vats:
        found["customer_vat"] = vats[0]
    return found


def _split_code(rest):
    """Split "AC-7731 Blue widget" into a code and a description. A code has a digit and no spaces."""
    tokens = rest.split(None, 1)
    if (
        tokens
        and re.search(r"\d", tokens[0])
        and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9\-_./]{2,}", tokens[0])
        and (re.search(r"[A-Za-z\-_/]", tokens[0]))
    ):
        return tokens[0], (tokens[1] if len(tokens) > 1 else "")
    paren = re.search(r"\(([A-Za-z0-9][A-Za-z0-9\-_./]{2,})\)", rest)
    if paren and re.search(r"\d", paren.group(1)):
        return paren.group(1), (rest[: paren.start()] + rest[paren.end() :]).strip()
    return "", rest


def _free_line(raw):
    """Read one sentence-like item line, such as "12 x AC-7731 @ 4.50" or "Blue widget - 40"."""
    line = raw.strip()
    if not line or NOT_ITEM.match(line):
        return None
    match = QTY_FIRST.match(line) or QTY_LAST.match(line)
    if not match:
        return None
    qty = parse_amount(match.group("qty"))
    rest = match.group("rest").strip(" -:,.")
    unit = (match.group("unit") or "").lower()
    price = None
    for pattern in (PRICE_PAREN, PRICE_AT):
        price_match = pattern.search(rest)
        if price_match:
            price = parse_amount(price_match.group(1))
            rest = (rest[: price_match.start()] + rest[price_match.end() :]).strip(" -:,.")
            break
    if (
        qty is None
        or qty <= 0
        or len(re.findall(r"[A-Za-z]", rest)) < 2
        or re.search(r"\d{1,2}[./]\d{1,2}[./]\d{2,4}", line)
    ):
        return None
    code, description = _split_code(rest)
    return {
        "code": code,
        "alt_codes": [],
        "barcode": "",
        "description": description,
        "qty": qty,
        "unit": unit,
        "price": price,
        "serials": [],
        "conf": 75,
    }


def parse_text(text, kind=None):
    """Read an order or dispatch note from text. Returns a document dict with a `lines` list."""
    text = text or ""
    result = extract_header_fields(text, kind)
    lines, roles, in_table, last = [], None, False, None
    for raw in text.splitlines():
        serial_match = SERIAL_LINE.match(raw)
        if serial_match and last is not None:
            last["serials"] += roles_lib.split_serials(serial_match.group(1))
            continue
        cells = [cell for cell in SPLIT_CELLS.split(raw.strip()) if cell]
        head = roles_lib.header_roles(cells) if len(cells) >= 2 else None
        if head:
            roles, in_table, last = head, True, None
            continue
        if in_table:
            if not raw.strip() or STOP_LINE.match(raw):
                in_table = False
                continue
            line = roles_lib.line_from_cells(cells, roles)
            if line:
                line["conf"] = 90
                lines.append(line)
                last = line
            continue
        if STOP_LINE.match(raw):
            continue
        line = _free_line(raw)
        if line:
            lines.append(line)
            last = line
    result["lines"] = lines
    return result
