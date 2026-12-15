"""Turn raw text into clean values: amounts, dates, tax numbers.

This file is copied from the author's Local Reader project (same author), so this module
needs no other module. It has no Odoo imports.
"""

import re
from datetime import date

MONTHS = {
    "jan": 1,
    "january": 1,
    "januar": 1,
    "janvier": 1,
    "enero": 1,
    "januari": 1,
    "feb": 2,
    "february": 2,
    "februar": 2,
    "fevrier": 2,
    "février": 2,
    "febrero": 2,
    "februari": 2,
    "mar": 3,
    "march": 3,
    "märz": 3,
    "maerz": 3,
    "mars": 3,
    "marzo": 3,
    "maart": 3,
    "apr": 4,
    "april": 4,
    "avril": 4,
    "abril": 4,
    "may": 5,
    "mai": 5,
    "mayo": 5,
    "mei": 5,
    "jun": 6,
    "june": 6,
    "juni": 6,
    "juin": 6,
    "junio": 6,
    "jul": 7,
    "july": 7,
    "juli": 7,
    "juillet": 7,
    "julio": 7,
    "aug": 8,
    "august": 8,
    "août": 8,
    "aout": 8,
    "agosto": 8,
    "augustus": 8,
    "sep": 9,
    "sept": 9,
    "september": 9,
    "septembre": 9,
    "septiembre": 9,
    "oct": 10,
    "october": 10,
    "oktober": 10,
    "octobre": 10,
    "octubre": 10,
    "okt": 10,
    "nov": 11,
    "november": 11,
    "novembre": 11,
    "noviembre": 11,
    "dec": 12,
    "december": 12,
    "dezember": 12,
    "décembre": 12,
    "decembre": 12,
    "diciembre": 12,
    "dez": 12,
}
_MONTH_WORD = r"[A-Za-zéûä]{3,10}\.?"

_CODES = "EUR|USD|GBP|INR|CHF|AUD|CAD|NZD|SEK|NOK|DKK|AED|SAR|SGD|JPY"


def _amount_regex(group_marks):
    """A number with optional grouping and decimals."""
    return re.compile(
        r"(?<![\w.,/-])"
        r"(?P<neg>[-(]\s?)?"
        rf"(?:[€$£₹]|{_CODES})?\s?"
        rf"(?P<num>\d{{1,3}}(?:[{group_marks}]\d{{3}})+(?:[.,]\d{{1,2}})?|\d+(?:[.,]\d{{1,2}})?)"
        rf"(?:\s?(?:[€$£₹]|{_CODES}))?"
        r"(?P<tail>-|\))?"
        r"(?![\w/%]|[.,]\d|-\d)"
    )


AMOUNT_RE = _amount_regex(",. '’\u00a0")
# A space between numbers can be a column gap: in "10 110.00" the 10 is a quantity.
AMOUNT_NO_SPACE_RE = _amount_regex(",.'’")

_DMY_RE = re.compile(r"(?<![\d.])(\d{1,2})[./\-](\d{1,2})[./\-](\d{4}|\d{2})(?!\d)")
_YMD_RE = re.compile(r"(?<!\d)(\d{4})[./\-](\d{1,2})[./\-](\d{1,2})(?!\d)")
_D_MON_Y_RE = re.compile(rf"(?<!\d)(\d{{1,2}})(?:st|nd|rd|th)?\.?[ \-/]?({_MONTH_WORD})[ ,\-/]*(\d{{4}}|\d{{2}})(?!\d)")
_MON_D_Y_RE = re.compile(rf"({_MONTH_WORD})[ \-]?(\d{{1,2}})(?:st|nd|rd|th)?[, \-]+(\d{{4}})(?!\d)")

_OCR_ZERO_RE = re.compile(r"(?<=[\d.,])[Oo](?=[\d.,]|$)")
_OCR_ONE_RE = re.compile(r"(?<=[\d.,])[lI|](?=[\d.,]|$)")
EURO_VAT_PREFIXES = (
    "AT",
    "BE",
    "CY",
    "DE",
    "EE",
    "EL",
    "ES",
    "FI",
    "FR",
    "HR",
    "IE",
    "IT",
    "LT",
    "LU",
    "LV",
    "MT",
    "NL",
    "PT",
    "SI",
    "SK",
)

CURRENCY_SYMBOLS = {"€": "EUR", "£": "GBP", "₹": "INR", "$": "USD"}
CURRENCY_CODES = _CODES.split("|")

VAT_RE = re.compile(
    r"\b("
    r"(?:AT|BE|BG|CY|CZ|DE|DK|EE|EL|ES|FI|FR|GB|HR|HU|IE|IT|LT|LU|LV|MT|NL|PL|PT|RO|SE|SI|SK|XI|CH)"
    r"[ ]?[0-9][0-9A-Z.\-]{6,13}[0-9A-Z]"
    r"|\d{2}[A-Z]{5}\d{4}[A-Z]\d[A-Z0-9]{2}"  # India GSTIN
    r"|\d{2}-\d{7}"  # US EIN
    r"|\d{15}"  # Gulf tax number
    r")\b"
)


# A tax number the document names, in any other country's format, such as "VAT: VEN123456".
LABELLED_VAT_RE = re.compile(
    r"\b(?:VAT|GSTIN|GST|TRN|TAX ID|ABN)\b\s*(?:(?:NUMBER|NO|ID|REG(?:ISTRATION)?(?:\s+NO)?)\b\.?)?\s*[:#]\s*"
    r"([A-Z0-9][A-Z0-9\-]{5,19})(?![.,]?\d)"
)


def fix_ocr_digits(token):
    """OCR often reads 0 as O and 1 as l inside numbers. Fix a letter only when it
    sits among digits, so IE6388047V and IH-21891 stay as they are."""
    if sum(c.isdigit() for c in token) < 2 or not token[0].isdigit():
        return token
    token = _OCR_ONE_RE.sub("1", _OCR_ZERO_RE.sub("0", token))
    return re.sub(r"(?<=\d);(?=\d)", ",", token)


def parse_amount(text):
    """Return a float for one amount in any common format, or None."""
    if text is None:
        return None
    match = AMOUNT_RE.search(str(text).strip())
    return _amount_from_match(match) if match else None


def _amount_from_match(match):
    raw = re.sub(r"[ '’ ]", "", match.group("num"))
    last_comma, last_dot = raw.rfind(","), raw.rfind(".")
    decimal_sep: str | None
    if last_comma >= 0 and last_dot >= 0:
        decimal_sep = "," if last_comma > last_dot else "."
    elif last_comma >= 0 or last_dot >= 0:
        sep = "," if last_comma >= 0 else "."
        tail = len(raw) - raw.rfind(sep) - 1
        # 1,234 has three digits after the mark so it is grouping; 12,50 is a decimal.
        decimal_sep = None if tail == 3 else sep
    else:
        decimal_sep = None
    if decimal_sep:
        other = "," if decimal_sep == "." else "."
        raw = raw.replace(other, "").replace(decimal_sep, ".")
    else:
        raw = raw.replace(",", "").replace(".", "")
    try:
        value = float(raw)
    except ValueError:
        return None
    if (match.group("neg") or "").strip() in ("-", "(") or match.group("tail"):
        value = -value
    return round(value, 2)


def find_amounts(text, spaces=True):
    """Return all amounts in the text as (value, start, end, has_decimals).
    With spaces=False, a space never groups digits (use it on table rows)."""
    found = []
    for match in (AMOUNT_RE if spaces else AMOUNT_NO_SPACE_RE).finditer(text):
        value = _amount_from_match(match)
        if value is None:
            continue
        has_decimals = bool(re.search(r"[.,]\d{1,2}$", match.group("num")))
        found.append((value, match.start(), match.end(), has_decimals))
    return found


def _valid(year, month, day):
    if year < 100:
        year += 2000
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def find_dates(text, order="dmy"):
    """Return (iso_date, start, end) for each date found, in text order.
    `order` decides how 03/04/2026 is read: dmy (day first) or mdy (month first)."""
    found = []
    taken: list[tuple[int, int]] = []

    def add(iso, match):
        if iso and not any(s < match.end() and match.start() < e for s, e in taken):
            taken.append((match.start(), match.end()))
            found.append((iso, match.start(), match.end()))

    for match in _YMD_RE.finditer(text):
        add(_valid(int(match[1]), int(match[2]), int(match[3])), match)
    for match in _DMY_RE.finditer(text):
        first, second, year = int(match[1]), int(match[2]), int(match[3])
        day, month = (second, first) if order == "mdy" else (first, second)
        if month > 12 and day <= 12:  # the order hint is wrong for this one
            day, month = month, day
        add(_valid(year, month, day), match)
    for match in _D_MON_Y_RE.finditer(text):
        month_num = MONTHS.get(match[2].lower().rstrip("."))
        if month_num is not None:
            add(_valid(int(match[3]), month_num, int(match[1])), match)
    for match in _MON_D_Y_RE.finditer(text):
        month_num = MONTHS.get(match[1].lower().rstrip("."))
        if month_num is not None:
            add(_valid(int(match[3]), month_num, int(match[2])), match)
    return sorted(found, key=lambda item: item[1])


def parse_date(text, order="dmy"):
    dates = find_dates(text or "", order)
    return dates[0][0] if dates else None


def detect_date_order(text, currency=None):
    """Decide day-first or month-first from the document itself.
    A date such as 25/03/2026 proves day-first. Returns (order, sure)."""
    votes_dmy = votes_mdy = 0
    for match in _DMY_RE.finditer(text):
        first, second = int(match[1]), int(match[2])
        if first > 12 >= second:
            votes_dmy += 1
        elif second > 12 >= first:
            votes_mdy += 1
    if votes_dmy and not votes_mdy:
        return "dmy", True
    if votes_mdy and not votes_dmy:
        return "mdy", True
    return ("mdy" if currency == "USD" else "dmy"), False


def normalize_vat(value):
    return re.sub(r"[^0-9A-Z]", "", (value or "").upper())


def find_vats(text):
    upper = text.upper()
    found = [normalize_vat(m.group(1)) for m in VAT_RE.finditer(upper)]
    if found:
        return found
    named = (normalize_vat(m.group(1)) for m in LABELLED_VAT_RE.finditer(upper))
    # Letters or 8+ digits, so that a tax amount such as "VAT: 125000" is not taken as a number.
    return [value for value in named if re.search(r"[A-Z]", value) or len(value) >= 8]


def find_currency(text):
    """Return the most frequent currency in the text, or None."""
    counts: dict[str, int] = {}
    for symbol, code in CURRENCY_SYMBOLS.items():
        if symbol in text:
            counts[code] = counts.get(code, 0) + text.count(symbol)
    for code in CURRENCY_CODES:
        hits = len(re.findall(rf"\b{code}\b", text))
        if hits:
            counts[code] = counts.get(code, 0) + hits + 1
    return max(counts, key=lambda code: counts[code]) if counts else None


def same_text(left, right):
    """Compare two text values, ignoring case, spaces and punctuation."""

    def clean(value):
        return re.sub(r"[\W_]+", "", (value or "").casefold())

    return clean(left) == clean(right)
