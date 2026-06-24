"""Runtime configuration, loaded from ``POSTMARK_*`` environment variables."""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Settings sourced from the environment with a ``POSTMARK_`` prefix.

    The MCP client (e.g. Claude Desktop) is responsible for injecting these into the
    spawned process via its server config ``env`` block.
    """

    model_config = SettingsConfigDict(env_prefix="POSTMARK_", extra="ignore")

    server_token: str = Field(
        ...,
        min_length=1,
        description="Postmark server API token, sent as the X-Postmark-Server-Token header.",
    )
    read_only: bool = Field(
        default=False,
        description="When true, every mutating tool (incl. sending email) is hidden and blocked.",
    )
    base_url: str = Field(
        default="https://api.postmarkapp.com",
        description="Postmark API base URL (override for testing).",
    )
    timeout: float = Field(
        default=30.0,
        gt=0,
        description="Per-request timeout in seconds.",
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings, failing fast with an actionable message if misconfigured.

    Raises :class:`SystemExit` (rather than a raw ``ValidationError``) so a misconfigured
    MCP client surfaces the problem at startup instead of on the first tool call.
    """
    try:
        return Settings()
    except ValidationError as exc:
        raise SystemExit(
            "postmark-mcp: configuration error.\n"
            "POSTMARK_SERVER_TOKEN is required (set it in your MCP client's env block).\n\n"
            f"{exc}"
        ) from exc
