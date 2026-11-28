# Security

## Reporting a vulnerability

If you believe you have found a security issue in DocInbox, please email **hello@dhirennarola.com** with:

- A description of the issue and how to reproduce it.
- Your environment (Python version, how DocInbox is installed).
- Whether you need a coordinated disclosure timeline.

Do not open a public GitHub issue for undisclosed security problems.

## Scope

DocInbox reads files you point it at locally. It does not send data to external services unless you explicitly enable AI (`--allow-ai` or the MCP `allow_ai` flag) and configure a provider (`anthropic` or `openai-compatible` with `--ai-base-url`). Keys may come from `--api-key` or `DOCINBOX_AI_KEY`.

## Data handling

- Learning rules are stored in a local JSON file (default: `~/.docinbox/learned.json`).
- The MCP server runs on stdio and does not open network ports by itself.