import asyncio
import time

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from backend.auth import sign
from backend.contracts import TOOLS


async def execute(
    user: dict, name: str, args: dict | None = None, *, draft: str | None = None
) -> tuple[dict, int]:
    if name not in TOOLS | {"discover"}:
        raise ValueError("Unknown tool")
    start = time.monotonic()
    token = sign(user["sub"], user["sid"], "mcp", 30, name, draft=draft)
    async with (
        asyncio.timeout(12),
        httpx.AsyncClient(
            headers={"Authorization": "Bearer " + token},
            transport=httpx.AsyncHTTPTransport(retries=1),
            timeout=8,
        ) as client,
    ):
        async with streamable_http_client("http://mcp:8001/mcp", http_client=client) as (
            read,
            write,
            _,
        ):
            async with ClientSession(read, write) as session:
                await session.initialize()
                names = {t.name for t in (await session.list_tools()).tools}
                if name == "discover":
                    data = {"tools": sorted(names)}
                else:
                    if name not in names:
                        raise RuntimeError("Missing tool")
                    result = await session.call_tool(name, args or {})
                    if result.isError or result.structuredContent is None:
                        raise RuntimeError("Tool failed")
                    data = result.structuredContent
    return data, round((time.monotonic() - start) * 1000)
