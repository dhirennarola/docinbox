# Contributing

Thank you for helping improve DocInbox.

## What helps most

Real documents that parse badly, or fixtures that should score higher but do not. Please include:

- File format and a redacted sample (no real company names unless you have permission).
- Your catalogue row for the product line.
- What you expected in the JSON output.

## Development setup

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[test,mcp]"
```

Regenerate fixture files after editing `tests/fixtures_data.py`:

```bash
python scripts/write_fixtures.py
```

## Checks before you open a pull request

```bash
ruff check .
ruff format --check .
mypy
python -m pytest -q --cov=docinbox --cov-fail-under=80 tests
```

Optional MCP smoke test (requires `.[mcp]`):

```bash
python scripts/mcp_smoke.py
```

## Licence

By contributing, you agree that your contributions are licensed under the MIT License.