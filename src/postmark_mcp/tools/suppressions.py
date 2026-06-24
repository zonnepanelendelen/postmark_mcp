"""Suppression-list tools, scoped to a message stream (read + write)."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from fastmcp import Context, FastMCP
from fastmcp.exceptions import ToolError
from pydantic import Field

from ._common import WRITE_TAGS, get_client, prune_none, read_annotations, write_annotations

StreamId = Annotated[str, Field(description="Message stream ID (commonly 'outbound').")]


def register(mcp: FastMCP) -> None:
    @mcp.tool(annotations=read_annotations("List Suppressions"))
    async def list_suppressions(
        ctx: Context,
        stream_id: StreamId = "outbound",
        suppression_reason: Annotated[
            Literal["HardBounce", "SpamComplaint", "ManualSuppression"] | None,
            Field(description="Filter by suppression reason."),
        ] = None,
        origin: Annotated[
            Literal["Recipient", "Customer", "Admin"] | None,
            Field(description="Filter by origin."),
        ] = None,
        email_address: Annotated[
            str | None, Field(description="Filter to a specific suppressed address.")
        ] = None,
        fromdate: Annotated[str | None, Field(description="Start date, YYYY-MM-DD.")] = None,
        todate: Annotated[str | None, Field(description="End date, YYYY-MM-DD.")] = None,
    ) -> dict[str, Any]:
        """List suppressions for a message stream, with optional filters."""
        params = prune_none(
            {
                "SuppressionReason": suppression_reason,
                "Origin": origin,
                "EmailAddress": email_address,
                "fromdate": fromdate,
                "todate": todate,
            }
        )
        return await get_client(ctx).get(
            f"/message-streams/{stream_id}/suppressions/dump", params=params
        )

    @mcp.tool(
        tags=WRITE_TAGS,
        annotations=write_annotations("Create Suppressions", destructive=False),
    )
    async def create_suppressions(
        ctx: Context,
        email_addresses: Annotated[
            list[str], Field(description="Up to 50 addresses to add to the suppression list.")
        ],
        stream_id: StreamId = "outbound",
    ) -> dict[str, Any]:
        """Add up to 50 addresses to a stream's suppression list. BLOCKED in read-only mode."""
        if not email_addresses:
            raise ToolError("Provide at least one email address.")
        if len(email_addresses) > 50:
            raise ToolError("Cannot suppress more than 50 addresses per request.")
        payload = {"Suppressions": [{"EmailAddress": addr} for addr in email_addresses]}
        return await get_client(ctx).post(
            f"/message-streams/{stream_id}/suppressions", json=payload
        )

    @mcp.tool(tags=WRITE_TAGS, annotations=write_annotations("Delete Suppressions"))
    async def delete_suppressions(
        ctx: Context,
        email_addresses: Annotated[
            list[str], Field(description="Up to 50 addresses to remove/reactivate.")
        ],
        stream_id: StreamId = "outbound",
    ) -> dict[str, Any]:
        """Remove up to 50 addresses from a stream's suppression list (reactivate them).

        SpamComplaint suppressions cannot be deleted. BLOCKED in read-only mode.
        """
        if not email_addresses:
            raise ToolError("Provide at least one email address.")
        if len(email_addresses) > 50:
            raise ToolError("Cannot delete more than 50 addresses per request.")
        payload = {"Suppressions": [{"EmailAddress": addr} for addr in email_addresses]}
        return await get_client(ctx).post(
            f"/message-streams/{stream_id}/suppressions/delete", json=payload
        )
