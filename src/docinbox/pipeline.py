"""Read a file end to end: parse, optional AI, match catalogue, apply learning."""

import logging
import os
from pathlib import Path

from .catalogue import load_catalogue, load_customer_codes
from .learn import LearnStore
from .lib import reader
from .lib.ai import AnthropicProvider
from .matcher import match_all
from .schema import document_to_json
from .totals import check_totals, extract_document_total

DEFAULT_MODEL = "claude-sonnet-5-5"
MAX_FILE_BYTES = 25 * 1024 * 1024

logger = logging.getLogger(__name__)


def read_path(path, body_text=""):
    """Read one file from disk. Returns raw reader dict."""
    path = Path(path)
    size = path.stat().st_size
    if size > MAX_FILE_BYTES:
        raise ValueError(f"File is too large ({size} bytes). The limit is {MAX_FILE_BYTES} bytes.")
    content = path.read_bytes()
    attachments = [(path.name, content)]
    return reader.read_inputs(attachments, body_text=body_text)


def process(
    path,
    catalogue_path,
    *,
    sender=None,
    customer_codes_path=None,
    learn_store=None,
    allow_ai=False,
    ai_provider=None,
    api_key=None,
    model=DEFAULT_MODEL,
    body_text="",
):
    learn_store = learn_store or LearnStore()
    catalogue = load_catalogue(catalogue_path)
    customer_codes = load_customer_codes(customer_codes_path) if customer_codes_path else {}

    raw = read_path(path, body_text=body_text)
    step = raw.get("step")
    warnings = []

    if not raw.get("lines") and allow_ai:
        provider = ai_provider
        if provider is None and api_key:
            provider = AnthropicProvider(api_key, model)
        if provider is None:
            warnings.append("AI fallback requested but no provider or API key was given.")
        else:
            ai_result = provider.extract(raw.get("text") or body_text, raw.get("kind") or "order")
            if ai_result.get("lines"):
                raw.update({k: v for k, v in ai_result.items() if v})
                step = "ai"
                warnings.append("Document lines were filled using AI.")
    elif not raw.get("lines") and not allow_ai:
        warnings.append("No lines found. Pass --allow-ai to try AI extraction.")

    matched = match_all(raw, catalogue, customer_codes, sender, learn_store)
    doc_total = extract_document_total(raw.get("text") or "")
    matched_lines_for_totals = [
        {"price": ln.get("price"), "quantity": ln.get("quantity")} for ln in matched.get("lines") or []
    ]
    totals_info = check_totals(matched_lines_for_totals, doc_total)

    meta = {
        "sender": sender or "",
        "read_step": step or "",
        "source_file": os.path.basename(str(path)),
        "warnings": warnings,
    }
    return document_to_json(raw, matched, totals_info, meta)
