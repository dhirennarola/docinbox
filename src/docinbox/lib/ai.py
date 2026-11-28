"""Optional step: ask the customer's own AI to read a document that the cheaper steps could not read.

It is off by default. When it is on, the document text is sent to the AI service with the customer's
own key (or a local endpoint that needs no key). Claude (Anthropic API) and any OpenAI-compatible
API (Ollama, Groq, Gemini, OpenRouter, etc.) are built in. Any object with an `extract(text, kind)` method
can replace them, which is how the tests run with a fake.
"""

import json
import os
import re
from collections.abc import Callable
from typing import Any
from urllib.parse import urljoin

import requests

from .normalize import parse_amount

TIMEOUT = int(os.environ.get("DOCINBOX_AI_TIMEOUT", "120"))
# Set DOCINBOX_AI_REASONING=none to turn off "thinking" on local reasoning models (much faster).
REASONING = os.environ.get("DOCINBOX_AI_REASONING", "")
MAX_TEXT = 15000
ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_VERSION = "2023-06-01"
DEFAULT_OPENAI_BASE = "http://localhost:11434/v1"
AI_CONFIDENCE = 70  # a line read by AI is shown for a person to check
AI_NOT_IN_TEXT = 35  # the value is not in the document text: probably made up

PROMPT = (
    "You read one {what}. Reply with one JSON object and nothing else, in this shape: "
    '{{"party_name": str|null, "party_vat": str|null, "reference": str|null, '
    '"lines": [{{"code": str|null, "description": str|null, "quantity": number, "unit": str|null, '
    '"price": number|null, "serials": [str]}}]}}. '
    "Use null when a value is not in the text. Never guess. Do not add lines that are not in the text."
)

EXTRACTION_LINE_KEYS = frozenset({"code", "description", "quantity", "unit", "price", "serials"})


def build_prompt(text, kind):
    what = "supplier dispatch note" if kind == "dispatch" else "customer order"
    return PROMPT.format(what=what), f"Document text:\n{text[:MAX_TEXT]}"


def validate_extraction_data(data: Any) -> bool:
    """Check the AI JSON matches the allowed extraction shape before catalogue matching."""
    if not isinstance(data, dict):
        return False
    for key in data:
        if key not in ("party_name", "party_vat", "reference", "lines"):
            return False
    lines = data.get("lines")
    if lines is None:
        return True
    if not isinstance(lines, list):
        return False
    for item in lines:
        if not isinstance(item, dict):
            return False
        for key in item:
            if key not in EXTRACTION_LINE_KEYS:
                return False
        qty = item.get("quantity")
        if qty is not None and not isinstance(qty, (int, float)) and parse_amount(qty) is None:
            return False
        serials = item.get("serials")
        if serials is not None and (not isinstance(serials, list) or any(not isinstance(s, str) for s in serials)):
            return False
    return True


def parse_reply(content, text):
    """Turn the AI reply into a document dict. Values missing from the text get low confidence."""
    match = re.search(r"\{.*\}", content or "", re.DOTALL)
    if not match:
        return {}
    try:
        data = json.loads(match.group())
    except ValueError:
        return {}
    if not validate_extraction_data(data):
        return {}
    haystack = re.sub(r"\W+", "", text.casefold())
    lines = []
    for item in data.get("lines") or []:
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

    def __init__(self, api_key, model, post: Callable[..., Any] = requests.post):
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


class OpenAICompatibleProvider:
    """Chat Completions on any OpenAI-compatible base URL (Ollama, Groq, Gemini, OpenRouter, etc.)."""

    def __init__(self, base_url, api_key, model, post: Callable[..., Any] = requests.post):
        self.base_url = (base_url or DEFAULT_OPENAI_BASE).rstrip("/")
        self.api_key = api_key or ""
        self.model = model
        self.post = post

    def extract(self, text, kind):
        system, user = build_prompt(text, kind)
        url = urljoin(self.base_url + "/", "chat/completions")
        headers = {"content-type": "application/json"}
        if self.api_key:
            headers["authorization"] = f"Bearer {self.api_key}"
        payload: dict[str, Any] = {
            "model": self.model,
            "temperature": 0,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        if REASONING:
            payload["reasoning_effort"] = REASONING
        response = self.post(url, timeout=TIMEOUT, headers=headers, json=payload)
        response.raise_for_status()
        body = response.json()
        choice = (body.get("choices") or [{}])[0]
        message = choice.get("message") or {}
        content = message.get("content") or ""
        return parse_reply(content, text)


def resolve_ai_provider(
    *,
    kind: str,
    api_key: str | None = None,
    model: str | None = None,
    base_url: str | None = None,
    injected=None,
    post: Callable[..., Any] = requests.post,
):
    """Build a provider from CLI/MCP flags. Returns injected provider unchanged when set."""
    if injected is not None:
        return injected
    key = (api_key or os.environ.get("DOCINBOX_AI_KEY") or "").strip()
    if kind == "openai-compatible":
        return OpenAICompatibleProvider(base_url or DEFAULT_OPENAI_BASE, key, model or "qwen3.5:9b", post=post)
    if kind == "anthropic":
        if not key:
            return None
        return AnthropicProvider(key, model or "claude-sonnet-5-5", post=post)
    return None
