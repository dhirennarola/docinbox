"""Check that line amounts add up to the document total when a total is present."""

import re

from .lib.normalize import parse_amount


def _line_extended(price, qty):
    if price is None:
        return None
    return round(float(price) * float(qty), 2)


def extract_document_total(text):
    """Find the total the document states. An amount that is not called a total is never used."""
    if not text:
        return None
    best = None
    for match in re.finditer(
        r"(?:grand\s+total|amount\s+(?:due|payable)|balance\s+due|total\s+(?:due|amount)|\btotal\b)\s*[:#]?\s*([^\n]{1,40})",
        text,
        re.I,
    ):
        value = parse_amount(match.group(1))
        if value is not None and value > 0:
            best = value
    return best


def check_totals(lines, document_total, tolerance=0.02):
    """Return totals block with check_ok flag."""
    parts = [_line_extended(line.get("price"), line.get("quantity")) for line in lines]
    parts = [p for p in parts if p is not None]
    lines_sum = round(sum(parts), 2) if parts else None
    if document_total is None and lines_sum is None:
        return {
            "document_total": None,
            "lines_sum": lines_sum,
            "check_ok": True,
            "confidence": 0,
            "reason": "No prices or document total to check.",
        }
    if document_total is None:
        return {
            "document_total": None,
            "lines_sum": lines_sum,
            "check_ok": True,
            "confidence": 50,
            "reason": "Line prices found but no document total on the file.",
        }
    if lines_sum is None:
        return {
            "document_total": document_total,
            "lines_sum": None,
            "check_ok": True,
            "confidence": 50,
            "reason": "Document total found but line prices are missing.",
        }
    ok = abs(lines_sum - document_total) <= tolerance
    return {
        "document_total": document_total,
        "lines_sum": lines_sum,
        "check_ok": ok,
        "confidence": 95 if ok else 40,
        "reason": (
            "Line sum matches document total."
            if ok
            else f"Line sum {lines_sum} does not match document total {document_total}."
        ),
    }
