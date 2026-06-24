"""Tool registration. Each area module exposes ``register(mcp)``."""

from __future__ import annotations

from fastmcp import FastMCP

from . import bounces, email, messages, stats, suppressions, templates

_MODULES = (email, templates, bounces, messages, stats, suppressions)


def register_all(mcp: FastMCP) -> None:
    """Register every tool module's tools on the given server."""
    for module in _MODULES:
        module.register(mcp)
