"""Bounce and delivery-stats tools (read + one write)."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from fastmcp import Context, FastMCP
from pydantic import Field

from ._common import WRITE_TAGS, get_client, prune_none, read_annotations, write_annotations

BounceType = Literal[
    "HardBounce",
    "Transient",
    "Unsubscribe",
    "Subscribe",
    "AutoResponder",
    "AddressChange",
    "DnsError",
    "SpamNotification",
    "OpenRelayTest",
    "Unknown",
    "SoftBounce",
    "VirusNotification",
    "ChallengeVerification",
    "BadEmailAddress",
    "SpamComplaint",
    "ManuallyDeactivated",
    "Unconfirmed",
    "Blocked",
    "SMTPApiError",
    "InboundError",
    "DMARCPolicy",
    "TemplateRenderingFailed",
]


def register(mcp: FastMCP) -> None:
    @mcp.tool(annotations=read_annotations("Get Delivery Stats"))
    async def get_delivery_stats(ctx: Context) -> dict[str, Any]:
        """Get aggregate delivery statistics, including a per-type bounce breakdown."""
        return await get_client(ctx).get("/deliverystats")

    @mcp.tool(annotations=read_annotations("List Bounces"))
    async def list_bounces(
        ctx: Context,
        count: Annotated[int, Field(ge=1, le=500, description="Bounces per page (max 500).")] = 100,
        offset: Annotated[int, Field(ge=0, description="Number of bounces to skip.")] = 0,
        bounce_type: Annotated[
            BounceType | None, Field(description="Filter by bounce type.")
        ] = None,
        inactive: Annotated[
            bool | None, Field(description="Filter by whether the address is deactivated.")
        ] = None,
        email_filter: Annotated[
            str | None, Field(description="Filter by recipient email (substring).")
        ] = None,
        tag: str | None = None,
        message_id: Annotated[
            str | None, Field(description="Filter by Postmark message ID.")
        ] = None,
        fromdate: Annotated[str | None, Field(description="Start date, YYYY-MM-DD.")] = None,
        todate: Annotated[str | None, Field(description="End date, YYYY-MM-DD.")] = None,
        messagestream: str | None = None,
    ) -> dict[str, Any]:
        """Search bounces with optional filters (paginated; up to 10,000 results)."""
        params = prune_none(
            {
                "count": count,
                "offset": offset,
                "type": bounce_type,
                "inactive": inactive,
                "emailFilter": email_filter,
                "tag": tag,
                "messageID": message_id,
                "fromdate": fromdate,
                "todate": todate,
                "messagestream": messagestream,
            }
        )
        return await get_client(ctx).get("/bounces", params=params)

    @mcp.tool(annotations=read_annotations("Get Bounce"))
    async def get_bounce(
        ctx: Context,
        bounce_id: Annotated[int, Field(description="Numeric bounce ID.")],
    ) -> dict[str, Any]:
        """Get the full detail record for a single bounce."""
        return await get_client(ctx).get(f"/bounces/{bounce_id}")

    @mcp.tool(annotations=read_annotations("Get Bounce Dump"))
    async def get_bounce_dump(
        ctx: Context,
        bounce_id: Annotated[int, Field(description="Numeric bounce ID.")],
    ) -> dict[str, Any]:
        """Get the raw SMTP source/dump of a single bounce."""
        return await get_client(ctx).get(f"/bounces/{bounce_id}/dump")

    @mcp.tool(
        tags=WRITE_TAGS,
        annotations=write_annotations("Activate Bounce", destructive=False, idempotent=True),
    )
    async def activate_bounce(
        ctx: Context,
        bounce_id: Annotated[int, Field(description="Numeric bounce ID to reactivate.")],
    ) -> dict[str, Any]:
        """Reactivate a deactivated address tied to a bounce. BLOCKED in read-only mode."""
        return await get_client(ctx).put(f"/bounces/{bounce_id}/activate")
