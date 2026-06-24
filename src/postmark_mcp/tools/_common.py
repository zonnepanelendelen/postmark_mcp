"""Helpers shared across tool modules."""

from __future__ import annotations

from typing import Any

from fastmcp import Context
from mcp.types import ToolAnnotations

from ..client import PostmarkClient

#: Tag applied to every mutating tool. Disabled in read-only mode via ``mcp.disable``.
WRITE_TAGS = {"write"}


def get_client(ctx: Context) -> PostmarkClient:
    """Return the shared :class:`PostmarkClient` from the FastMCP lifespan context."""
    return ctx.lifespan_context["client"]


def prune_none(data: dict[str, Any]) -> dict[str, Any]:
    """Drop keys whose value is ``None`` so optional fields are omitted from requests."""
    return {key: value for key, value in data.items() if value is not None}


def to_postmark_headers(headers: dict[str, str] | None) -> list[dict[str, str]] | None:
    """Convert a simple ``{name: value}`` mapping into Postmark's ``[{Name, Value}]`` form."""
    if not headers:
        return None
    return [{"Name": name, "Value": value} for name, value in headers.items()]


def read_annotations(title: str) -> ToolAnnotations:
    """Annotations for a non-mutating tool."""
    return ToolAnnotations(
        title=title,
        readOnlyHint=True,
        idempotentHint=True,
        openWorldHint=True,
    )


def write_annotations(
    title: str,
    *,
    destructive: bool = True,
    idempotent: bool = False,
) -> ToolAnnotations:
    """Annotations for a mutating tool (also tag the tool with :data:`WRITE_TAGS`)."""
    return ToolAnnotations(
        title=title,
        readOnlyHint=False,
        destructiveHint=destructive,
        idempotentHint=idempotent,
        openWorldHint=True,
    )
