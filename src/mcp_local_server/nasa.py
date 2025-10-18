import json
import os
from datetime import datetime, timedelta, timezone
from typing import Optional, Sequence

import httpx
from dotenv import load_dotenv

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.shared.exceptions import McpError
from mcp.types import EmbeddedResource, ImageContent, TextContent, Tool
from models.donki_models import APIResult, CMEInput, DonkiTools, FLRInput, GSTInput

load_dotenv()

# ============= Config =============
NASA_API_BASE = os.getenv("NASA_DONKI_URL")
NASA_API_KEY = os.getenv(
    "NASA_API_KEY"
)  # Replace with your valid NASA API key if available


# ============= Helper functions =============
def format_default_dates(start: Optional[str], end: Optional[str]) -> tuple[str, str]:
    """Return (startDate, endDate) with proper defaults."""
    today_utc = datetime.now(timezone.utc).date()

    if end is None:
        end_date = today_utc
    else:
        end_date = datetime.strptime(end, "%Y-%m-%d").date()

    if start is None:
        start_date = end_date - timedelta(days=30)
    else:
        start_date = datetime.strptime(start, "%Y-%m-%d").date()

    return start_date.isoformat(), end_date.isoformat()


async def call_donki_api(path: str, params: dict) -> list:
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{NASA_API_BASE}/{path}", params=params)
        resp.raise_for_status()
        return resp.json()


# ============= DONKI Server Logic =============
class DonkiServer:
    async def get_cme(self, inp: CMEInput) -> APIResult:
        startDate, endDate = format_default_dates(inp.startDate, inp.endDate)
        params = {"startDate": startDate, "endDate": endDate, "api_key": NASA_API_KEY}
        data = await call_donki_api("CME", params)
        return APIResult(data=data)

    async def get_solar_flare(self, inp: FLRInput) -> APIResult:
        startDate, endDate = format_default_dates(inp.startDate, inp.endDate)
        params = {"startDate": startDate, "endDate": endDate, "api_key": NASA_API_KEY}
        data = await call_donki_api("FLR", params)
        return APIResult(data=data)

    async def get_geomagnetic_storm(self, inp: GSTInput) -> APIResult:
        startDate, endDate = format_default_dates(inp.startDate, inp.endDate)
        params = {"startDate": startDate, "endDate": endDate, "api_key": NASA_API_KEY}
        data = await call_donki_api("GST", params)
        return APIResult(data=data)


# ============= MCP Server =============
async def serve() -> None:
    server = Server("mcp-donki")
    ds = DonkiServer()

    @server.list_tools()
    async def list_tools() -> list[Tool]:
        return [
            Tool(
                name=DonkiTools.CME.value,
                description="Fetch Coronal Mass Ejection (CME) events from NASA’s DONKI API. "
                "Takes startDate and endDate (YYYY-MM-DD); defaults to the last 30 days from today (UTC).",
                inputSchema=CMEInput.model_json_schema(),
            ),
            Tool(
                name=DonkiTools.FLR.value,
                description="Fetch Solar Flare (FLR) events from NASA’s DONKI API. "
                "Takes startDate and endDate (YYYY-MM-DD); defaults to the last 30 days from today (UTC).",
                inputSchema=FLRInput.model_json_schema(),
            ),
            Tool(
                name=DonkiTools.GST.value,
                description="Fetch Geomagnetic Storm (GST) events from NASA’s DONKI API. "
                "Takes startDate and endDate (YYYY-MM-DD); defaults to the last 30 days from today (UTC).",
                inputSchema=GSTInput.model_json_schema(),
            ),
        ]

    @server.call_tool()
    async def call_tool(
        name: str, arguments: dict
    ) -> Sequence[TextContent | ImageContent | EmbeddedResource]:
        try:
            if name == DonkiTools.CME.value:
                inp = CMEInput(**arguments)
                result = await ds.get_cme(inp)
            elif name == DonkiTools.FLR.value:
                inp = FLRInput(**arguments)
                result = await ds.get_solar_flare(inp)
            elif name == DonkiTools.GST.value:
                inp = GSTInput(**arguments)
                result = await ds.get_geomagnetic_storm(inp)
            else:
                raise ValueError(f"Unknown tool name: {name}")

            return [TextContent(type="text", text=json.dumps(result.dict(), indent=2))]
        except Exception as e:
            raise McpError(f"Error processing DONKI tool '{name}': {str(e)}")

    options = server.create_initialization_options()
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, options)


if __name__ == "__main__":
    import asyncio

    asyncio.run(serve())
