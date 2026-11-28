"""MCP server (stdio): read_document, learn_correction, list_senders."""

import json
from pathlib import Path

from .learn import LearnStore
from .pipeline import DEFAULT_AI_PROVIDER, DEFAULT_MODEL, process


def read_document_tool(
    file_path: str,
    catalogue_path: str,
    sender: str = "",
    customer_codes_path: str = "",
    allow_ai: bool = False,
    learn_store_path: str = "",
    body_text: str = "",
    ai_provider: str = DEFAULT_AI_PROVIDER,
    ai_base_url: str = "",
    ai_model: str = "",
    api_key: str = "",
) -> str:
    path = Path(file_path)
    if not path.is_file():
        return json.dumps({"error": f"File not found: {file_path}"})
    cat = Path(catalogue_path)
    if not cat.is_file():
        return json.dumps({"error": f"Catalogue not found: {catalogue_path}"})
    store = LearnStore(learn_store_path or None)
    try:
        doc = process(
            path,
            cat,
            sender=sender or None,
            customer_codes_path=customer_codes_path or None,
            learn_store=store,
            allow_ai=allow_ai,
            body_text=body_text,
            api_key=api_key or None,
            model=ai_model or DEFAULT_MODEL,
            ai_provider_kind=ai_provider,
            ai_base_url=ai_base_url or None,
        )
    except ValueError as error:
        return json.dumps({"error": str(error)})
    return json.dumps(doc, ensure_ascii=False)


def learn_correction_tool(sender: str, extracted_json: str, corrected_json: str, learn_store_path: str = "") -> str:
    store = LearnStore(learn_store_path or None)
    extracted = json.loads(extracted_json)
    corrected = json.loads(corrected_json)
    count = store.learn_from_correction(sender, extracted, corrected)
    return json.dumps({"stored": count, "sender": sender})


def list_senders_tool(learn_store_path: str = "") -> str:
    store = LearnStore(learn_store_path or None)
    return json.dumps(store.list_senders())


def _run():
    try:
        from mcp.server.mcpserver import MCPServer
    except ImportError as error:
        raise SystemExit("Install docinbox with the mcp extra: pip install 'docinbox[mcp]'") from error

    mcp = MCPServer("docinbox")
    default_store = str(LearnStore().path)

    @mcp.tool()
    def read_document(
        file_path: str,
        catalogue_path: str,
        sender: str = "",
        customer_codes_path: str = "",
        allow_ai: bool = False,
        learn_store_path: str = default_store,
        body_text: str = "",
        ai_provider: str = DEFAULT_AI_PROVIDER,
        ai_base_url: str = "",
        ai_model: str = "",
        api_key: str = "",
    ) -> str:
        """Read one document from disk and return JSON."""
        return read_document_tool(
            file_path,
            catalogue_path,
            sender,
            customer_codes_path,
            allow_ai,
            learn_store_path,
            body_text,
            ai_provider,
            ai_base_url,
            ai_model,
            api_key,
        )

    @mcp.tool()
    def learn_correction(
        sender: str,
        extracted_json: str,
        corrected_json: str,
        learn_store_path: str = default_store,
    ) -> str:
        """Store field corrections for a sender."""
        return learn_correction_tool(sender, extracted_json, corrected_json, learn_store_path)

    @mcp.tool()
    def list_senders(learn_store_path: str = default_store) -> str:
        """List sender emails that have stored rules."""
        return list_senders_tool(learn_store_path)

    mcp.run(transport="stdio")


if __name__ == "__main__":
    _run()
