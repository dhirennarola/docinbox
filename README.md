# DocInbox

DocInbox is a small open-source Python library that reads business documents and turns them into clean JSON any ERP can import. It works with email text, PDF (text layer), CSV, XLSX, and UBL XML. It does not depend on Odoo, ERPNext, or any one vendor.

You get:

- A stable JSON shape with **confidence** and a plain **reason** on every field
- Product matching from your own **catalogue CSV** (code, barcode, name), plus optional customer-specific codes
- **Learning**: fix a document once per sender; the next file from that sender reuses your corrections
- Optional **AI** fallback (off by default; nothing is sent unless you pass `--allow-ai`)
- A **CLI** and an **MCP server** for agents

## Install

```bash
pip install .
# or with tests and MCP:
pip install ".[test,mcp]"
```

Needs Python 3.11 or newer.

## Catalogue

Create a CSV with columns `code`, `barcode`, and `name`:

```csv
code,barcode,name
INT-100,5901234123457,Item 7731 Blue Widget
SER-300,5901234987654,Serial Sensor
```

Optional second CSV maps a sender’s product codes to your catalogue:

```csv
sender,customer_code,catalogue_code
buyer@example.test,A-CODE-100,INT-100
```

## CLI

Read a file:

```bash
docinbox read order.csv --catalogue catalogue.csv --sender buyer@example.test --json out.json
```

Store corrections (learning):

```bash
docinbox read order.csv --catalogue catalogue.csv --sender buyer@example.test --json before.json
# edit before.json (or build a fixed copy)
docinbox learn order.csv --catalogue catalogue.csv --sender buyer@example.test --fix corrected.json
```

AI (only when you opt in):

```bash
docinbox read messy.txt --catalogue catalogue.csv --allow-ai --api-key "$ANTHROPIC_API_KEY"
```

Default model: `claude-sonnet-5-5`.

## JSON output (summary)

| Area | Fields |
|------|--------|
| Header | `document_type`, `reference`, `party.name`, `party.vat` |
| Each line | `product_code`, `source_code`, `description`, `quantity`, `unit`, `price`, `serials` |
| Totals | `document_total`, `lines_sum`, `check_ok` |
| Meta | `sender`, `read_step`, `warnings` |

Every value is an object: `{"value": ..., "confidence": 0-100, "reason": "..."}`.

## MCP server

```bash
docinbox-mcp
```

Requires `pip install "docinbox[mcp]"` (MCP Python SDK 2.x).

Tools (stdio):

- `read_document` — read a file; returns JSON (read-only on your files)
- `learn_correction` — save sender rules (writes only the learning store)
- `list_senders` — list known sender emails

## Use it with Claude

Add DocInbox to [Claude Code](https://docs.anthropic.com/en/docs/claude-code/mcp) (stdio):

```bash
claude mcp add docinbox -- docinbox-mcp
```

Or add this to **Claude Desktop** (`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "docinbox": {
      "command": "docinbox-mcp",
      "args": []
    }
  }
}
```

Use the full path to `docinbox-mcp` if it is not on your `PATH`. Nothing is sent to the network unless a tool call sets `allow_ai` to true and you have configured an API key.

## Limits

- One file per read; attachments are read in order until lines are found.
- Maximum file size: 25 MiB (larger files are rejected with a plain error).
- AI extraction is off unless you opt in (`--allow-ai` or MCP `allow_ai`).

## Fixtures and accuracy

Fictional sample documents live under `fixtures/documents/` (50 files: customer orders, supplier invoices, and dispatch notes across five formats).

Regenerate files:

```bash
python scripts/write_fixtures.py
```

Measure accuracy:

```bash
python scripts/accuracy_report.py
```

## Tests

```bash
pytest
```

## License

MIT — see [LICENSE](LICENSE).

## Need help connecting this to your ERP?
I'm Dhiren Narola, an independent ERP architect and AI automation engineer (22 live ERP projects in 13 countries). For set-up, custom formats or a full order-to-ERP pipeline at a fixed price, get in touch at **https://dhirennarola.com** or **hello@dhirennarola.com**.