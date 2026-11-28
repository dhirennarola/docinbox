"""Optional step: ask the customer's own AI to read a document that the cheaper steps could not read.

It is off by default. When it is on, the document text is sent to the AI service with the customer's
own key. Claude (Anthropic API) is the built-in choice. Any object with an `extract(text, kind)` method
can replace it, which is how the tests run with a fake.
"""

import json
import re

import requests

from .normalize import parse_amount

TIMEOUT = 60
MAX_TEXT = 15000
ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_VERSION = "2023-06-01"
AI_CONFIDENCE = 70  # a line read by AI is shown for a person to check
AI_NOT_IN_TEXT = 35  # the value is not in the document text: probably made up

PROMPT = (
    "You read one {what}. Reply with one JSON object and nothing else, in this shape: "
    '{{"party_name": str|null, "party_vat": str|null, "reference": str|null, '
    '"lines": [{{"code": str|null, "description": str|null, "quantity": number, "unit": str|null, '
    '"price": number|null, "serials": [str]}}]}}. '
    "Use null when a value is not in the text. Never guess. Do not add lines that are not in the text."
)


def build_prompt(text, kind):
    what = "supplier dispatch note" if kind == "dispatch" else "customer order"
    return PROMPT.format(what=what), f"Document text:\n{text[:MAX_TEXT]}"


def parse_reply(content, text):
    """Turn the AI reply into a document dict. Values missing from the text get low confidence."""
    match = re.search(r"\{.*\}", content or "", re.DOTALL)
    if not match:
        return {}
    try:
        data = json.loads(match.group())
    except ValueError:
        return {}
    if not isinstance(data, dict):
        return {}
    haystack = re.sub(r"\W+", "", text.casefold())
    lines = []
    for item in data.get("lines") or []:
        if not isinstance(item, dict):
            continue
        qty = parse_amount(item.get("quantity"))
        if qty is None or qty <= 0:
            continue
        code, description = str(item.get("code") or "").strip(), str(item.get("description") or "").strip()
        seen = any(value and re.sub(r"\W+", "", value.casefold()) in haystack for value in (code, description))
        lines.append(
            {
                "code": code,
                "alt_codes": [],
                "barcode": "",
                "description": description,
                "qty": qty,
                "unit": str(item.get("unit") or "").lower(),
                "price": parse_amount(item.get("price")),
                "serials": [str(s).strip() for s in item.get("serials") or [] if str(s).strip()],
                "conf": AI_CONFIDENCE if seen else AI_NOT_IN_TEXT,
            }
        )
    return {
        "customer_name": str(data.get("party_name") or "").strip(),
        "customer_vat": re.sub(r"[^0-9A-Z]", "", str(data.get("party_vat") or "").upper()),
        "customer_ref": str(data.get("reference") or "").strip(),
        "lines": lines,
    }


class AnthropicProvider:
    """Claude through the Anthropic Messages API, with the customer's own key."""

    def __init__(self, api_key, model, post=requests.post):
        self.api_key, self.model, self.post = api_key, model, post

    def extract(self, text, kind):
        system, user = build_prompt(text, kind)
        response = self.post(
            ANTHROPIC_URL,
            timeout=TIMEOUT,
            headers={
                "x-api-key": self.api_key,
                "anthropic-version": ANTHROPIC_VERSION,
                "content-type": "application/json",
            },
            json={
                "model": self.model,
                "max_tokens": 4096,
                "temperature": 0,
                "system": system,
                "messages": [{"role": "user", "content": user}],
            },
        )
        response.raise_for_status()
        content = "".join(block.get("text", "") for block in response.json().get("content", []))
        return parse_reply(content, text)
