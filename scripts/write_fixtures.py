#!/usr/bin/env python3
"""Write fixture files under fixtures/documents/."""

from pathlib import Path

from fpdf import FPDF

import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from fixtures_data import all_fixtures  # noqa: E402

OUT = ROOT / "fixtures" / "documents"


def pdf_bytes(text):
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.set_margins(15, 15, 15)
    pdf.add_page()
    pdf.set_font("Helvetica", size=10)
    for line in text.splitlines():
        line = line.replace("\t", " ")
        if not line.strip():
            pdf.ln(4)
            continue
        pdf.multi_cell(pdf.epw, 5, line)
    return bytes(pdf.output())


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    count = 0
    for fixture in all_fixtures():
        sub = OUT / fixture["name"]
        sub.mkdir(parents=True, exist_ok=True)
        (sub / "meta.json").write_text(
            __import__("json").dumps(
                {
                    "name": fixture["name"],
                    "sender": fixture["sender"],
                    "kind": fixture["kind"],
                    "body_text": fixture["body_text"],
                    "expected": fixture["expected"],
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        if fixture["body_text"] and not fixture["attachments"]:
            (sub / f"{fixture['name']}.txt").write_text(fixture["body_text"], encoding="utf-8")
            count += 1
            continue
        for item in fixture["attachments"]:
            if isinstance(item, str):
                name = item
                content = pdf_bytes(fixture.get("pdf_plaintext") or "")
            else:
                name, content = item
            (sub / name).write_bytes(content)
        count += 1
    print(f"Wrote {count} fixture folders to {OUT}")


if __name__ == "__main__":
    main()