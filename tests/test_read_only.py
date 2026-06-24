"""Tests for read-only mode: write tools must be hidden and uncallable."""

from __future__ import annotations

import httpx
import pytest
import respx
from fastmcp import Client

from postmark_mcp.config import Settings
from postmark_mcp.server import build_server

WRITE_TOOLS = {
    "send_email",
    "send_email_batch",
    "send_email_with_template",
    "send_email_batch_with_templates",
    "create_template",
    "edit_template",
    "delete_template",
    "activate_bounce",
    "create_suppressions",
    "delete_suppressions",
}


async def _tool_names(settings: Settings) -> set[str]:
    async with Client(build_server(settings)) as client:
        return {tool.name for tool in await client.list_tools()}


async def test_full_mode_exposes_write_tools(settings: Settings) -> None:
    names = await _tool_names(settings)
    assert WRITE_TOOLS <= names
    assert "get_delivery_stats" in names


async def test_read_only_hides_every_write_tool(ro_settings: Settings) -> None:
    names = await _tool_names(ro_settings)
    assert names.isdisjoint(WRITE_TOOLS)
    # Read tools remain available.
    assert "get_delivery_stats" in names
    assert "list_templates" in names
    assert "search_outbound_messages" in names


async def test_read_only_blocks_calling_a_write_tool(
    ro_settings: Settings, mock_api: respx.MockRouter
) -> None:
    # Even if the upstream call would succeed, the tool must be unreachable.
    route = mock_api.post("/email").mock(return_value=httpx.Response(200, json={"MessageID": "x"}))
    async with Client(build_server(ro_settings)) as client:
        with pytest.raises(Exception):  # noqa: B017 - FastMCP raises ToolError/McpError
            await client.call_tool(
                "send_email",
                {"from_email": "a@b.com", "to": "c@d.com", "subject": "hi", "text_body": "x"},
            )
    # The request never reached Postmark — it was blocked at the MCP layer.
    assert not route.called


async def test_read_only_still_allows_read_tool(
    ro_settings: Settings, mock_api: respx.MockRouter
) -> None:
    mock_api.get("/deliverystats").mock(return_value=httpx.Response(200, json={"InactiveMails": 0}))
    async with Client(build_server(ro_settings)) as client:
        result = await client.call_tool("get_delivery_stats", {})
    assert result.data == {"InactiveMails": 0}
