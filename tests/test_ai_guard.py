from pathlib import Path
from unittest.mock import MagicMock

from docinbox.lib.ai import AnthropicProvider, parse_reply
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
