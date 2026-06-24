"""FastMCP server wiring and entry point for postmark-mcp."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastmcp import FastMCP

from .client import PostmarkClient
from .config import Settings, get_settings
from .tools import register_all

INSTRUCTIONS = (
    "Tools for the Postmark API: send transactional email and monitor delivery "
    "(templates, bounces, outbound messages, stats, suppressions). Server-token scope only. "
    "In read-only mode every mutating tool — including all email-sending tools — is disabled."
)


def build_server(settings: Settings | None = None) -> FastMCP:
    """Construct the configured FastMCP server.

    When ``settings.read_only`` is true, all tools tagged ``write`` are disabled: they vanish
    from ``list_tools`` and any attempt to call them is rejected.
    """
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(_: FastMCP) -> AsyncIterator[dict[str, object]]:
        client = PostmarkClient(
            token=settings.server_token,
            base_url=settings.base_url,
            timeout=settings.timeout,
        )
        try:
            yield {"client": client}
        finally:
            await client.aclose()

    mcp = FastMCP(
        name="postmark-mcp",
        instructions=INSTRUCTIONS,
        mask_error_details=True,
        lifespan=lifespan,
    )
    register_all(mcp)
    if settings.read_only:
        mcp.disable(tags={"write"})
    return mcp


def main() -> None:
    """Console-script entry point. Runs over stdio (the transport MCP clients spawn)."""
    build_server().run()


if __name__ == "__main__":
    main()
