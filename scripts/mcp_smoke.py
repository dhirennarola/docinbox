#!/usr/bin/env python3
"""Stdio round-trip against docinbox-mcp (requires pip install '.[mcp]')."""

import asyncio
import json
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[1]


async def main() -> int:
    catalogue = str(ROOT / "fixtures" / "catalogue.csv")
    doc = str(ROOT / "fixtures" / "documents" / "csv_1" / "csv_1.csv")
    params = StdioServerParameters(command=sys.executable, args=["-m", "docinbox.mcp_server"])
    async with stdio_client(params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            tools = await session.list_tools()
            names = sorted(t.name for t in tools.tools)
            print("tools:", names)
            if names != ["learn_correction", "list_senders", "read_document"]:
                print("unexpected tool list", file=sys.stderr)
                return 1
            senders = await session.call_tool("list_senders", {})
            print("list_senders:", senders.content[0].text if senders.content else senders)
            read = await session.call_tool(
                "read_document",
                {
                    "file_path": doc,
                    "catalogue_path": catalogue,
                    "sender": "csv.buyer@alpine.test",
                },
            )
            payload = json.loads(read.content[0].text)
            print("read_document lines:", len(payload.get("lines", [])))
            if not payload.get("lines"):
                print("read_document returned no lines", file=sys.stderr)
                return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
