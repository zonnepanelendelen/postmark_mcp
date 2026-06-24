"""Outbound statistics tools (all read-only).

Every endpoint accepts the same optional filters: ``fromdate``/``todate`` (YYYY-MM-DD),
``tag``, and ``messagestream``.
"""

from __future__ import annotations

from typing import Annotated, Any

from fastmcp import Context, FastMCP
from pydantic import Field

from ._common import get_client, prune_none, read_annotations

Fromdate = Annotated[str | None, Field(description="Start date, YYYY-MM-DD.")]
Todate = Annotated[str | None, Field(description="End date, YYYY-MM-DD.")]


def register(mcp: FastMCP) -> None:
    async def _stats(
        ctx: Context,
        path: str,
        fromdate: str | None,
        todate: str | None,
        tag: str | None,
        messagestream: str | None,
    ) -> dict[str, Any]:
        params = prune_none(
            {
                "fromdate": fromdate,
                "todate": todate,
                "tag": tag,
                "messagestream": messagestream,
            }
        )
        return await get_client(ctx).get(path, params=params)

    @mcp.tool(annotations=read_annotations("Get Outbound Overview"))
    async def get_outbound_overview(
        ctx: Context,
        fromdate: Fromdate = None,
        todate: Todate = None,
        tag: str | None = None,
        messagestream: str | None = None,
    ) -> dict[str, Any]:
        """Get a brief overview of statistics for all outbound email."""
        return await _stats(ctx, "/stats/outbound", fromdate, todate, tag, messagestream)

    @mcp.tool(annotations=read_annotations("Get Sent Counts"))
    async def get_sent_counts(
        ctx: Context,
        fromdate: Fromdate = None,
        todate: Todate = None,
        tag: str | None = None,
        messagestream: str | None = None,
    ) -> dict[str, Any]:
        """Get the total count of sent emails, optionally bucketed over time."""
        return await _stats(ctx, "/stats/outbound/sends", fromdate, todate, tag, messagestream)

    @mcp.tool(annotations=read_annotations("Get Bounce Counts"))
    async def get_bounce_counts(
        ctx: Context,
        fromdate: Fromdate = None,
        todate: Todate = None,
        tag: str | None = None,
        messagestream: str | None = None,
    ) -> dict[str, Any]:
        """Get counts of bounced emails, broken down by bounce type."""
        return await _stats(ctx, "/stats/outbound/bounces", fromdate, todate, tag, messagestream)

    @mcp.tool(annotations=read_annotations("Get Spam Complaint Counts"))
    async def get_spam_counts(
        ctx: Context,
        fromdate: Fromdate = None,
        todate: Todate = None,
        tag: str | None = None,
        messagestream: str | None = None,
    ) -> dict[str, Any]:
        """Get the count of recipients who marked email as spam."""
        return await _stats(ctx, "/stats/outbound/spam", fromdate, todate, tag, messagestream)

    @mcp.tool(annotations=read_annotations("Get Open Counts"))
    async def get_open_counts(
        ctx: Context,
        fromdate: Fromdate = None,
        todate: Todate = None,
        tag: str | None = None,
        messagestream: str | None = None,
    ) -> dict[str, Any]:
        """Get counts of recipients who opened emails (requires open tracking)."""
        return await _stats(ctx, "/stats/outbound/opens", fromdate, todate, tag, messagestream)

    @mcp.tool(annotations=read_annotations("Get Click Counts"))
    async def get_click_counts(
        ctx: Context,
        fromdate: Fromdate = None,
        todate: Todate = None,
        tag: str | None = None,
        messagestream: str | None = None,
    ) -> dict[str, Any]:
        """Get counts of unique link clicks (requires link tracking)."""
        return await _stats(ctx, "/stats/outbound/clicks", fromdate, todate, tag, messagestream)
