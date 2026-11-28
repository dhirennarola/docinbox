"""Read a file end to end: parse, optional AI, match catalogue, apply learning."""

import logging
import os
from pathlib import Path

from .catalogue import load_catalogue, load_customer_codes
from .learn import LearnStore
from .lib import reader
from .lib.ai import resolve_ai_provider
from .matcher import match_all
from .schema import document_to_json
from .totals import check_totals, extract_document_total

DEFAULT_MODEL = "claude-sonnet-5-5"
DEFAULT_AI_PROVIDER = "anthropic"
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


LOW_CONFIDENCE = 80


def _score(matched):
    """How many useful fields were found: customer, plus product, quantity and price per line."""
    score = 1 if matched.get("party_name") else 0
    for line in matched.get("lines") or []:
        score += bool(line.get("catalogue_code")) + (line.get("quantity") is not None) + (line.get("price") is not None)
    return score


def _needs_ai(raw, matched):
    """Ask the AI when the rules found no lines, or when free text gave weak or incomplete lines."""
    lines = matched.get("lines") or []
    if not lines:
        return True
    if raw.get("step") == "structured":
        return False
    if not matched.get("party_name"):
        return True
    return any(
        not line.get("catalogue_code")
        or line.get("match_confidence", 0) < LOW_CONFIDENCE
        or line.get("quantity") is None
        for line in lines
    )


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
    ai_provider_kind=DEFAULT_AI_PROVIDER,
    ai_base_url=None,
    body_text="",
):
    learn_store = learn_store or LearnStore()
    catalogue = load_catalogue(catalogue_path)
    customer_codes = load_customer_codes(customer_codes_path) if customer_codes_path else {}

    raw = read_path(path, body_text=body_text)
    step = raw.get("step")
    warnings = []

    matched = match_all(raw, catalogue, customer_codes, sender, learn_store)

    if allow_ai and _needs_ai(raw, matched):
        provider = resolve_ai_provider(
            kind=ai_provider_kind,
            api_key=api_key,
            model=model,
            base_url=ai_base_url,
            injected=ai_provider,
        )
        if provider is None:
            warnings.append("AI fallback requested but no provider or API key was given.")
        else:
            ai_result = provider.extract(raw.get("text") or body_text, raw.get("kind") or "order")
            if ai_result.get("lines"):
                ai_raw = {**raw, **{k: v for k, v in ai_result.items() if v}}
                ai_matched = match_all(ai_raw, catalogue, customer_codes, sender, learn_store)
                # Keep the AI reading only when it matches more fields than the rules did.
                if _score(ai_matched) > _score(matched):
                    raw, matched, step = ai_raw, ai_matched, "ai"
                    warnings.append("Document lines were filled using AI.")
    elif not raw.get("lines") and not allow_ai:
        warnings.append("No lines found. Pass --allow-ai to try AI extraction.")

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
