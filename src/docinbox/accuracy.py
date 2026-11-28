"""Score extracted JSON against fixture expectations."""

from pathlib import Path

from .learn import LearnStore
from .pipeline import process

ORDER_LINE_FIELDS = ("product", "qty", "unit", "price")
SINGLE_UNITS = {"", "pcs", "pc", "piece", "pieces", "unit", "units", "ea", "each", "x", "c62", "nos"}


def _field(doc, path):
    node = doc
    for part in path.split("."):
        if not isinstance(node, dict):
            return None
        node = node.get(part, {})
    if isinstance(node, dict) and "value" in node:
        return node.get("value")
    return node


def _norm_unit(text):
    return (text or "").strip().lower()


def fixture_path(docs_root, fixture):
    folder = docs_root / fixture["name"]
    if not fixture["attachments"]:
        return folder / f"{fixture['name']}.txt", fixture["body_text"]
    for item in fixture["attachments"]:
        name = item if isinstance(item, str) else item[0]
        return folder / name, fixture["body_text"]
    return None, fixture["body_text"]


def score_fixture(doc, fixture):
    expected = fixture["expected"]
    hits, total, detail = 0, 0, []
    exp_name = expected.get("partner", "")
    got_name = _field(doc, "party.name")
    total += 1
    if not exp_name:
        conf = (doc.get("party") or {}).get("name", {}).get("confidence", 0)
        ok = not got_name or conf < 85
    else:
        ok = got_name == exp_name
    if ok:
        hits += 1
    else:
        detail.append((fixture["name"], "partner", f"got {got_name!r}"))
    exp_lines = expected.get("lines") or []
    got_lines = doc.get("lines") or []
    if len(got_lines) != len(exp_lines):
        detail.append((fixture["name"], "line_count", f"{len(got_lines)} vs {len(exp_lines)}"))
        total += len(exp_lines) * len(ORDER_LINE_FIELDS)
        return hits, total, detail
    for gline, eline in zip(got_lines, exp_lines):
        fields = list(ORDER_LINE_FIELDS)
        if fixture["kind"] == "dispatch":
            fields = [f for f in fields if f != "price"]
            fields.append("serials")
        total += len(fields)
        exp_code = eline.get("product_code")
        got_code = _field(gline, "product_code")
        if exp_code:
            if got_code == exp_code:
                hits += 1
            else:
                detail.append((fixture["name"], "product", (gline.get("product_code") or {}).get("reason", "miss")))
        elif got_code:
            detail.append((fixture["name"], "product", "unexpected product"))
        else:
            hits += 1
        exp_qty = eline.get("qty", 0)
        got_qty = _field(gline, "quantity")
        if float(got_qty or 0) == float(exp_qty):
            hits += 1
        else:
            detail.append((fixture["name"], "qty", f"{got_qty} vs {exp_qty}"))
        exp_unit = _norm_unit(eline.get("unit", ""))
        got_unit = _norm_unit(_field(gline, "unit"))
        if exp_unit in SINGLE_UNITS:
            unit_ok = got_unit in SINGLE_UNITS
        else:
            unit_ok = got_unit == exp_unit
        if unit_ok:
            hits += 1
        else:
            detail.append((fixture["name"], "unit", f"{got_unit} vs {exp_unit}"))
        if "price" in fields:
            exp_price = eline.get("price")
            got_price = _field(gline, "price")
            if round(float(got_price or 0), 2) == round(float(exp_price), 2):
                hits += 1
            else:
                detail.append((fixture["name"], "price", f"{got_price} vs {exp_price}"))
        if "serials" in fields:
            want = sorted(eline.get("serials") or [])
            got = sorted(_field(gline, "serials") or [])
            if got == want:
                hits += 1
            else:
                detail.append((fixture["name"], "serials", f"{got} vs {want}"))
    return hits, total, detail


def score_all(fixtures, catalogue_path, docs_root, store: LearnStore):
    all_hits, all_total, by_layout = 0, 0, {}
    for fixture in fixtures:
        path, body = fixture_path(docs_root, fixture)
        if not path or not path.exists():
            continue
        doc = process(path, catalogue_path, sender=fixture["sender"], learn_store=store, body_text=body or "")
        hits, total, misses = score_fixture(doc, fixture)
        layout = fixture["expected"].get("layout", fixture["kind"])
        bucket = by_layout.setdefault(layout, {"hits": 0, "total": 0, "misses": []})
        bucket["hits"] += hits
        bucket["total"] += total
        bucket["misses"].extend(misses)
        all_hits += hits
        all_total += total
    rate = round(100 * all_hits / all_total, 1) if all_total else 0.0
    layouts = {
        layout: {
            "hits": data["hits"],
            "total": data["total"],
            "rate": round(100 * data["hits"] / data["total"], 1) if data["total"] else 0.0,
        }
        for layout, data in sorted(by_layout.items())
    }
    return {"hits": all_hits, "total": all_total, "rate": rate, "by_layout": layouts}


def apply_one_correction_per_sender(fixtures, catalogue_path, docs_root, store: LearnStore):
    import json

    by_sender = {}
    for fixture in fixtures:
        by_sender.setdefault(fixture["sender"], []).append(fixture)
    for sender, items in sorted(by_sender.items()):
        fixture = sorted(items, key=lambda f: f["name"])[0]
        expected = fixture["expected"]
        if not expected.get("partner") and fixture.get("planted") == "unknown_customer":
            continue
        path, body = fixture_path(docs_root, fixture)
        extracted = process(path, catalogue_path, sender=sender, learn_store=store, body_text=body or "")
        corrected = json.loads(json.dumps(extracted))
        if expected.get("partner"):
            corrected["party"]["name"]["value"] = expected["partner"]
        for cline, eline in zip(corrected.get("lines") or [], expected.get("lines") or []):
            code = eline.get("product_code")
            if code:
                cline["product_code"]["value"] = code
        store.learn_from_correction(sender, extracted, corrected)