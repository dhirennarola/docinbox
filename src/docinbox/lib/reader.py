"""The reading ladder: cheapest step first, stop at the first step that finds lines.

1. Structured files: UBL XML, CSV, XLSX.
2. PDF text layer.
3. Plain text (email body, text files).
Optional AI and per-sender learned rules are applied by the DocInbox pipeline after reading.
"""

import os

from . import tabular
from .pdf import pdf_text
from .text_rows import detect_kind, extract_header_fields, parse_text
from .ubl import parse_ubl

STEP_STRUCTURED, STEP_PDF, STEP_TEXT = "structured", "pdf_text", "text"


def _decode(content):
    if isinstance(content, str):
        return content
    for encoding in ("utf-8", "cp1252"):
        try:
            return content.decode(encoding)
        except UnicodeDecodeError:
            continue
    return content.decode("latin-1", "replace")


def read_inputs(attachments, body_text="", kind_hint=None):
    """attachments: list of (file name, bytes). Returns a document dict.
    Keys: kind, customer_name, customer_vat, customer_ref, lines, step, text, warnings."""
    shown, pdf_texts, plain_texts, structured = [], [], [], None
    for name, content in attachments:
        extension = os.path.splitext(name or "")[1].lower().lstrip(".")
        result = None
        try:
            if extension == "xml":
                result = parse_ubl(content)
            elif extension in ("csv", "tsv"):
                rows = tabular.rows_from_csv(content)
                result = tabular.read_table(rows)
                shown.append(f"--- {name} ---\n" + "\n".join("  ".join(r) for r in rows))
            elif extension in ("xlsx", "xlsm"):
                rows = tabular.rows_from_xlsx(content)
                result = tabular.read_table(rows)
                shown.append(f"--- {name} ---\n" + "\n".join("  ".join(r) for r in rows))
            elif extension == "pdf":
                text = pdf_text(content)
                pdf_texts.append(text)
                shown.append(f"--- {name} ---\n{text}" if text else f"--- {name} --- (no text layer)")
            elif extension in ("txt", "text", "eml", "md"):
                text = _decode(content)
                plain_texts.append(text)
                shown.append(f"--- {name} ---\n{text}")
        except Exception as error:  # a broken file must not stop the other files
            shown.append(f"--- {name} --- (could not be read: {type(error).__name__})")
        if result and result.get("lines") and structured is None:
            structured = result
        if extension == "xml" and result:
            shown.append(f"--- {name} ---\n" + _decode(content)[:6000])
    if body_text:
        shown.insert(0, body_text)
    all_text = "\n".join([body_text or "", *pdf_texts, *plain_texts])
    names = " ".join(name or "" for name, _content in attachments)
    if kind_hint:
        kind = kind_hint
    elif structured and structured.get("from_xml"):
        kind = structured["kind"]
    else:
        kind = detect_kind(all_text + " " + names)

    result, step = None, None
    if structured:
        result, step = structured, STEP_STRUCTURED
    else:
        for text in pdf_texts:
            parsed = parse_text(text, kind)
            if parsed["lines"]:
                result, step = parsed, STEP_PDF
                break
        if result is None:
            for text in [body_text or "", *plain_texts]:
                parsed = parse_text(text, kind)
                if parsed["lines"]:
                    result, step = parsed, STEP_TEXT
                    break
    result = dict(result or {"lines": []})
    result["step"] = step
    result["kind"] = kind
    # Fill header fields the chosen step did not have, from any other text.
    fallback = extract_header_fields(all_text, kind)
    for key in ("customer_name", "customer_vat", "customer_ref"):
        if not result.get(key):
            result[key] = fallback[key]
    result["text"] = "\n\n".join(piece for piece in shown if piece)
    return result
