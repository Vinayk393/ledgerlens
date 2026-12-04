import json
import os
import sys

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from ledgerlens.repository.db import engine
from ledgerlens.tools.service import Tools

pytestmark = pytest.mark.skipif(
    os.getenv("LEDGERLENS_INTEGRATION") != "1", reason="requires PostgreSQL snapshot"
)


@pytest.mark.asyncio
async def test_real_stdio_transport():
    params = StdioServerParameters(
        command=sys.executable, args=["-m", "ledgerlens.mcp.server"], env={**os.environ}
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            listing = await session.list_tools()
            assert {t.name for t in listing.tools} == {
                "aggregate_complaints",
                "compare_periods",
                "search_narratives",
                "get_complaint",
                "list_complaints",
            }
            for name, args in [
                ("list_complaints", {"filters": {"state": "CA"}, "limit": 2}),
                ("aggregate_complaints", {"filters": {"state": "CA"}}),
                ("search_narratives", {"query": "billing"}),
                ("get_complaint", {"complaint_id": "9999983"}),
            ]:
                response = await session.call_tool(name, {"args": args})
                assert not response.isError
                parsed = json.loads(response.content[0].text)
                assert parsed == Tools(engine()).dispatch(name, args)
