"""Per-sender corrections stored in a JSON file and reused on the next document."""

import json
from pathlib import Path

from .lib import matching

DEFAULT_STORE = Path.home() / ".docinbox" / "learned.json"


def _learning_key(code, description):
    for raw in (code, description):
        key = matching.norm_key(raw)
        if key:
            return key
    return ""


class LearnStore:
    def __init__(self, path=None):
        self.path = Path(path or DEFAULT_STORE)
        self.data = self._load()

    def _load(self):
        if not self.path.exists():
            return {"senders": {}}
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return {"senders": {}}

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    def get_sender(self, email):
        email = (email or "").strip().lower()
        return self.data.setdefault("senders", {}).setdefault(
            email, {"rules": {"product": {}, "qty_factor": {}, "price": {}}}
        )

    def list_senders(self):
        return sorted(self.data.get("senders", {}).keys())

    def product_rule(self, email, key):
        sender = self.get_sender(email)
        rule = sender.get("rules", {}).get("product", {}).get(key)
        return rule

    def apply_learned_party(self, email):
        sender = self.get_sender(email)
        return sender.get("party_name", "")

    def learn_from_correction(self, email, extracted, corrected):
        """Compare extracted JSON to corrected JSON and store rules."""
        email = (email or "").strip().lower()
        if not email:
            return 0
        sender = self.get_sender(email)
        rules = sender.setdefault("rules", {"product": {}, "qty_factor": {}, "price": {}})
        count = 0
        party = corrected.get("party", {})
        if isinstance(party.get("name"), dict):
            name = party["name"].get("value")
        else:
            name = party.get("name") if isinstance(party, dict) else None
        if name and name != _field_value(extracted, "party", "name"):
            sender["party_name"] = name
            count += 1
        ext_lines = extracted.get("lines") or []
        cor_lines = corrected.get("lines") or []
        for ext, cor in zip(ext_lines, cor_lines, strict=False):
            src_code = _field_value(ext, "source_code") or _field_value(ext, "product_code")
            src_text = _field_value(ext, "description")
            key = _learning_key(src_code, src_text)
            if not key:
                continue
            cat = _field_value(cor, "catalogue_code") or _field_value(cor, "product_code")
            if cat and cat != _field_value(ext, "catalogue_code"):
                rules["product"][key] = {"catalogue_code": cat, "source": src_code or src_text}
                count += 1
            ext_qty = _num(_field_value(ext, "quantity"))
            cor_qty = _num(_field_value(cor, "quantity"))
            if ext_qty and cor_qty and ext_qty != cor_qty and src_code:
                factor = round(cor_qty / ext_qty, 6)
                rules["qty_factor"][key] = {"factor": factor, "source": src_code or src_text}
                count += 1
            ext_price = _num(_field_value(ext, "price"))
            cor_price = _num(_field_value(cor, "price"))
            if cor_price is not None and ext_price != cor_price:
                rules["price"][key] = {"price": cor_price, "source": src_code or src_text}
                count += 1
        if count:
            sender["correction_count"] = sender.get("correction_count", 0) + count
            self.save()
        return count


def _field_value(doc, *path):
    node = doc
    for part in path:
        if not isinstance(node, dict):
            return None
        node = node.get(part)
    if isinstance(node, dict) and "value" in node:
        return node.get("value")
    return node


def _num(value):
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def learning_key(line):
    return _learning_key(
        line.get("code") or line.get("source_code", ""), line.get("description") or line.get("source_text", "")
    )
