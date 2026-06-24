"""Outbound message monitoring tools (all read-only)."""

from __future__ import annotations

from typing import Annotated, Any

from fastmcp import Context, FastMCP
from pydantic import Field

from ._common import get_client, prune_none, read_annotations


def register(mcp: FastMCP) -> None:
    @mcp.tool(annotations=read_annotations("Search Outbound Messages"))
    async def search_outbound_messages(
        ctx: Context,
        count: Annotated[
            int, Field(ge=1, le=500, description="Messages per page (max 500).")
        ] = 100,
        offset: Annotated[int, Field(ge=0, description="Number of messages to skip.")] = 0,
        recipient: Annotated[str | None, Field(description="Filter by recipient address.")] = None,
        fromemail: Annotated[str | None, Field(description="Filter by sender address.")] = None,
        tag: str | None = None,
        status: Annotated[
            str | None, Field(description="Filter by status, e.g. 'sent' or 'queued'.")
        ] = None,
        subject: str | None = None,
        fromdate: Annotated[str | None, Field(description="Start date, YYYY-MM-DD.")] = None,
        todate: Annotated[str | None, Field(description="End date, YYYY-MM-DD.")] = None,
        messagestream: str | None = None,
    ) -> dict[str, Any]:
        """Search outbound messages with optional filters (paginated; up to 10,000 results)."""
        params = prune_none(
            {
                "count": count,
                "offset": offset,
                "recipient": recipient,
                "fromemail": fromemail,
                "tag": tag,
                "status": status,
                "subject": subject,
                "fromdate": fromdate,
                "todate": todate,
                "messagestream": messagestream,
            }
        )
        return await get_client(ctx).get("/messages/outbound", params=params)

    @mcp.tool(annotations=read_annotations("Get Outbound Message Details"))
    async def get_outbound_message_details(
        ctx: Context,
        message_id: Annotated[str, Field(description="Postmark outbound message ID.")],
    ) -> dict[str, Any]:
        """Get full detail for one outbound message, including body and message events."""
        return await get_client(ctx).get(f"/messages/outbound/{message_id}/details")

    @mcp.tool(annotations=read_annotations("Search Message Opens"))
    async def search_message_opens(
        ctx: Context,
        count: Annotated[int, Field(ge=1, le=500, description="Events per page (max 500).")] = 100,
        offset: Annotated[int, Field(ge=0, description="Number of events to skip.")] = 0,
        recipient: str | None = None,
        tag: str | None = None,
        messagestream: str | None = None,
    ) -> dict[str, Any]:
        """Search email open events across outbound messages (requires open tracking)."""
        params = prune_none(
            {
                "count": count,
                "offset": offset,
                "recipient": recipient,
                "tag": tag,
                "messagestream": messagestream,
            }
        )
        return await get_client(ctx).get("/messages/outbound/opens", params=params)

    @mcp.tool(annotations=read_annotations("Search Message Clicks"))
    async def search_message_clicks(
        ctx: Context,
        count: Annotated[int, Field(ge=1, le=500, description="Events per page (max 500).")] = 100,
        offset: Annotated[int, Field(ge=0, description="Number of events to skip.")] = 0,
        recipient: str | None = None,
        tag: str | None = None,
        messagestream: str | None = None,
    ) -> dict[str, Any]:
        """Search link click events across outbound messages (requires link tracking)."""
        params = prune_none(
            {
                "count": count,
                "offset": offset,
                "recipient": recipient,
                "tag": tag,
                "messagestream": messagestream,
            }
        )
        return await get_client(ctx).get("/messages/outbound/clicks", params=params)
