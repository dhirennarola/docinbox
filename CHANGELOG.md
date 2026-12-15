# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed

- A tax number that the document names, such as `VAT: VEN123456`, is now read even when it has no European country prefix.
- A document with no stated total no longer takes its last amount (often a unit price) as the total.

## [0.1.0] - 2026-11-28

### Added

- Python library to read CSV, XLSX, PDF (text layer), UBL XML, and plain text into ERP-ready JSON.
- Product catalogue matching, per-sender learning, and optional AI extraction (off by default).
- `docinbox` CLI and `docinbox-mcp` MCP server (stdio) on MCP Python SDK 2.x.
- Fictional fixture set (50 documents) including supplier invoices, with an accuracy report script.
- CI workflow (Ruff, mypy, pytest on Python 3.11–3.13).

### Security

- 25 MiB per-file read limit in the processing pipeline.

[0.1.0]: https://github.com/dhirennarola/docinbox/releases/tag/v0.1.0