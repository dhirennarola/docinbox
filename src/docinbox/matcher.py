"""Match extracted lines to catalogue products with confidence and reason."""

from .lib import matching
from .lib.units import unit_kind
from .learn import LearnStore


def _resolve_catalogue_code(catalogue, code):
    if not code:
        return None, 0, ""
    key = matching.norm_key(code)
    found = catalogue["by_code"].get(key) if key else None
    if found:
        product = found[0]
        conf = 95 if len(found) == 1 else 60
        reason = (
            f"Matches catalogue code {code}"
            if len(found) == 1
            else f"Code {code} matches several catalogue items"
        )
        return product, conf, reason
    for product in catalogue["products"]:
        if matching.norm_key(product["code"]) == key:
            return product, 95, f"Matches catalogue code {code}"
    return None, 0, "No matching product in catalogue."


def match_party(extracted, sender_email, learn_store: LearnStore):
    learned = learn_store.apply_learned_party(sender_email) if sender_email else ""
    if learned:
        return learned, 98, "Learned from an earlier document of this sender"
    name = (extracted.get("customer_name") or "").strip()
    if name:
        return name, 80, "Name on the document"
    return "", 0, "No party name found. Choose one."


def match_line(line, catalogue, customer_codes, sender_email, learn_store: LearnStore):
    """Return enriched line dict with catalogue_code, confidence, reason per matched field."""
    code_key = matching.norm_key(line.get("code"))
    text_key = matching.norm_key(line.get("description"))
    rules = learn_store.get_sender(sender_email).get("rules", {}) if sender_email else {}
    product, confidence, reason = None, 0, "No matching product in catalogue."

    for key in (code_key, text_key):
        rule = key and rules.get("product", {}).get(key)
        if rule:
            product, confidence, reason = _resolve_catalogue_code(catalogue, rule.get("catalogue_code"))
            if product:
                confidence, reason = 98, "Learned from a correction for this sender"
                break

    if not product and sender_email:
        sender_map = customer_codes.get(sender_email.lower(), {})
        for key in (code_key, text_key):
            cat_code = sender_map.get(key) if key else None
            if cat_code:
                product, confidence, reason = _resolve_catalogue_code(catalogue, cat_code)
                if product:
                    confidence, reason = 96, "Matches this sender's customer-specific product code"
                    break

    if not product:
        for code in [line.get("code")] + list(line.get("alt_codes") or []):
            if code:
                product, confidence, reason = _resolve_catalogue_code(catalogue, code)
                if product:
                    break

    if not product:
        for code in (line.get("barcode"), line.get("code")):
            if code and code in catalogue["by_barcode"]:
                product = catalogue["by_barcode"][code]
                confidence, reason = 97, f"Matches barcode {code}"
                break

    if not product:
        text = line.get("description") or line.get("code")
        ranked = matching.rank_by_name(text, catalogue["index"]) if text else []
        if ranked:
            score, entry = ranked[0]
            confidence = min(matching.MAX_FUZZY_CONFIDENCE, int(score * 100))
            product = catalogue["by_id"][entry["id"]]
            reason = f"Name looks like {entry['name']} ({int(score * 100)}% similar)"
            if len(ranked) > 1 and score - ranked[1][0] < 0.06:
                confidence = max(0, confidence - 15)
                reason += f" Close to {ranked[1][1]['name']} too."

    qty = line["qty"]
    factor_rule = rules.get("qty_factor", {}).get(code_key) or rules.get("qty_factor", {}).get(text_key)
    if factor_rule:
        qty = round(qty * factor_rule["factor"], 4)
        reason = (reason or "") + f" Quantity times {factor_rule['factor']}, as learned."

    kind, size = unit_kind(line.get("unit"))
    unit_text = line.get("unit") or ""
    unit_confidence = 90
    unit_reason = "Unit read from document"
    if kind == "pack":
        unit_confidence = 50
        unit_reason = f"The unit {unit_text} has no known size. Check the quantity."

    price = line.get("price")
    price_rule = rules.get("price", {}).get(code_key) or rules.get("price", {}).get(text_key)
    if price_rule:
        price = price_rule["price"]
        reason = (reason or "") + " Price learned from a correction."

    read_conf = line.get("conf", 100)
    if product:
        confidence = min(confidence, read_conf + 20)
    else:
        confidence = 0

    return {
        "source_code": line.get("code") or "",
        "source_text": line.get("description") or "",
        "catalogue_code": product["code"] if product else "",
        "catalogue_name": product["name"] if product else "",
        "description": line.get("description") or "",
        "quantity": qty,
        "unit": unit_text,
        "price": price,
        "serials": list(line.get("serials") or []),
        "match_confidence": confidence,
        "match_reason": reason.strip(),
        "unit_confidence": unit_confidence,
        "unit_reason": unit_reason,
    }


def match_all(extracted, catalogue, customer_codes, sender_email, learn_store):
    party_name, party_conf, party_reason = match_party(extracted, sender_email, learn_store)
    lines = [match_line(line, catalogue, customer_codes, sender_email, learn_store) for line in extracted.get("lines") or []]
    return {
        "party_name": party_name,
        "party_confidence": party_conf,
        "party_reason": party_reason,
        "lines": lines,
    }