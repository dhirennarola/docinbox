"""Command line: docinbox read and docinbox learn."""

import argparse
import json
import sys
from pathlib import Path

from .learn import LearnStore
from .lib.ai import DEFAULT_OPENAI_BASE
from .pipeline import DEFAULT_AI_PROVIDER, DEFAULT_MODEL, process


def _load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def cmd_read(args):
    store = LearnStore(args.learn_store)
    doc = process(
        args.file,
        args.catalogue,
        sender=args.sender,
        customer_codes_path=args.customer_codes,
        learn_store=store,
        allow_ai=args.allow_ai,
        api_key=args.api_key,
        model=args.ai_model or DEFAULT_MODEL,
        ai_provider_kind=args.ai_provider,
        ai_base_url=args.ai_base_url or None,
        body_text=args.body or "",
    )
    text = json.dumps(doc, indent=2, ensure_ascii=False) + "\n"
    if args.json:
        Path(args.json).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


def cmd_learn(args):
    store = LearnStore(args.learn_store)
    extracted = (
        _load_json(args.extracted)
        if args.extracted
        else process(
            args.file,
            args.catalogue,
            sender=args.sender,
            customer_codes_path=args.customer_codes,
            learn_store=store,
            body_text=args.body or "",
        )
    )
    corrected = _load_json(args.fix)
    count = store.learn_from_correction(args.sender or "", extracted, corrected)
    sys.stderr.write(f"Stored {count} correction(s) for {args.sender or '(no sender)'}\n")
    return 0


def cmd_list_senders(args):
    store = LearnStore(args.learn_store)
    for email in store.list_senders():
        sys.stdout.write(f"{email}\n")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="docinbox", description="Read business documents into ERP-ready JSON")
    parser.add_argument(
        "--learn-store", default=None, help="Path to learned rules JSON (default: ~/.docinbox/learned.json)"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    read_p = sub.add_parser("read", help="Read one document file")
    read_p.add_argument("file", help="Path to PDF, CSV, XLSX, XML, or text file")
    read_p.add_argument("--catalogue", required=True, help="Product catalogue CSV (code, barcode, name)")
    read_p.add_argument("--json", help="Write output JSON here (stdout if omitted)")
    read_p.add_argument("--sender", help="Sender email for learned rules and customer codes")
    read_p.add_argument("--customer-codes", help="CSV mapping sender-specific codes to catalogue codes")
    read_p.add_argument("--body", help="Email body text when the file is an attachment only")
    read_p.add_argument("--allow-ai", action="store_true", help="Allow sending document text to AI when parsing fails")
    read_p.add_argument(
        "--ai-provider",
        choices=("openai-compatible", "anthropic"),
        default=DEFAULT_AI_PROVIDER,
        help="AI backend (default: anthropic)",
    )
    read_p.add_argument(
        "--ai-base-url",
        default="",
        help=f"OpenAI-compatible API base URL (default with --ai-provider openai-compatible: {DEFAULT_OPENAI_BASE})",
    )
    read_p.add_argument("--ai-model", default="", help=f"Model id (default: {DEFAULT_MODEL} for anthropic)")
    read_p.add_argument(
        "--api-key",
        default="",
        help="API key (falls back to DOCINBOX_AI_KEY env; often empty for local Ollama)",
    )

    learn_p = sub.add_parser("learn", help="Store corrections from a fixed JSON file")
    learn_p.add_argument("file", help="Original document (re-read unless --extracted is set)")
    learn_p.add_argument("--fix", required=True, help="Corrected JSON with the right values")
    learn_p.add_argument("--extracted", help="Skip re-read; use this JSON as the before state")
    learn_p.add_argument("--catalogue", required=True)
    learn_p.add_argument("--sender", required=True, help="Sender email to attach rules to")
    learn_p.add_argument("--customer-codes")
    learn_p.add_argument("--body")

    sub.add_parser("list-senders", help="List senders with stored rules")

    args = parser.parse_args(argv)
    if args.command == "read":
        return cmd_read(args)
    if args.command == "learn":
        return cmd_learn(args)
    if args.command == "list-senders":
        return cmd_list_senders(args)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
