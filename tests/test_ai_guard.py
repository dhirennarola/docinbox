import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest.mock import MagicMock

from docinbox.lib.ai import (
    AnthropicProvider,
    OpenAICompatibleProvider,
    parse_reply,
    resolve_ai_provider,
    validate_extraction_data,
)
from docinbox.pipeline import process

ROOT = Path(__file__).resolve().parents[1]


class FakeProvider:
    def extract(self, text, kind):
        return {
            "customer_name": "Alpine Retail",
            "customer_ref": "AI-1",
            "lines": [
                {
                    "code": "INT-100",
                    "description": "Blue Widget",
                    "qty": 1,
                    "unit": "pcs",
                    "price": 12.5,
                    "serials": [],
                    "conf": 70,
                }
            ],
        }


def test_parse_reply_requires_text():
    out = parse_reply('{"lines":[{"code":"MADEUP","description":"X","quantity":1}]}', "nothing here")
    assert out["lines"][0]["conf"] < 50


def test_validate_extraction_rejects_unknown_keys():
    assert not validate_extraction_data({"lines": [], "extra": 1})
    assert not validate_extraction_data({"lines": [{"code": "X", "quantity": 1, "rogue": True}]})
    assert validate_extraction_data({"lines": [{"code": "INT-100", "quantity": 2}]})


def test_parse_reply_rejects_invalid_schema():
    out = parse_reply('{"lines":[{"code":"INT-100","quantity":1,"extra":99}]}', "INT-100")
    assert not out.get("lines")


def test_ai_not_called_without_flag(tmp_path):
    catalogue = ROOT / "fixtures" / "catalogue.csv"
    messy = tmp_path / "empty.txt"
    messy.write_text("Hello\n", encoding="utf-8")
    doc = process(messy, catalogue, allow_ai=False)
    assert not doc["lines"]


def test_ai_called_with_flag(tmp_path):
    catalogue = ROOT / "fixtures" / "catalogue.csv"
    messy = tmp_path / "empty.txt"
    messy.write_text("Alpine Retail order", encoding="utf-8")
    doc = process(messy, catalogue, allow_ai=True, ai_provider=FakeProvider())
    assert doc["lines"]
    assert doc["meta"]["read_step"] == "ai"


def test_anthropic_requires_post():
    post = MagicMock()
    post.return_value.json.return_value = {
        "content": [{"text": '{"lines":[{"code":"INT-100","description":"X","quantity":1}]}'}]
    }
    post.return_value.raise_for_status = lambda: None
    provider = AnthropicProvider("fake-key", "claude-sonnet-5-5", post=post)
    result = provider.extract("INT-100 widget", "order")
    assert result["lines"]
    post.assert_called_once()


def test_resolve_openai_without_key():
    provider = resolve_ai_provider(kind="openai-compatible", api_key="", model="m")
    assert isinstance(provider, OpenAICompatibleProvider)
    assert resolve_ai_provider(kind="anthropic", api_key="") is None


def test_openai_compatible_chat_completions():
    captured = {}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            return

        def do_POST(self):
            length = int(self.headers.get("Content-Length", 0))
            captured["body"] = json.loads(self.rfile.read(length).decode())
            payload = json.dumps(
                {
                    "choices": [
                        {
                            "message": {
                                "content": '{"party_name":"Alpine Retail","lines":[{"code":"INT-100","quantity":2}]}'
                            }
                        }
                    ]
                }
            ).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(payload)

    server = HTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        provider = OpenAICompatibleProvider(f"http://127.0.0.1:{port}/v1", "", "test-model")
        result = provider.extract("Alpine Retail needs INT-100", "order")
        assert result["lines"]
        assert result["lines"][0]["qty"] == 2
        assert captured["body"]["model"] == "test-model"
        assert captured["body"]["messages"][0]["role"] == "system"
    finally:
        server.shutdown()


def test_ai_is_asked_only_when_rules_are_weak():
    from docinbox.pipeline import _needs_ai, _score

    good = {"party_name": "A", "lines": [{"catalogue_code": "X", "quantity": 1, "price": 2, "match_confidence": 95}]}
    weak = {"party_name": "A", "lines": [{"catalogue_code": "", "quantity": 1, "price": 2, "match_confidence": 0}]}
    assert _needs_ai({"step": "text"}, {"lines": []})
    assert not _needs_ai({"step": "structured"}, weak)
    assert not _needs_ai({"step": "text"}, good)
    assert _needs_ai({"step": "text"}, weak)
    assert _needs_ai({"step": "text"}, {**good, "party_name": ""})
    assert _score(good) == 4 and _score(weak) == 3
