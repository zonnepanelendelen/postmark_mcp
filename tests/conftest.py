"""Shared pytest fixtures."""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest
import respx
from fastmcp import Client

from postmark_mcp.config import Settings, get_settings
from postmark_mcp.server import build_server

BASE_URL = "https://api.postmarkapp.com"


@pytest.fixture(autouse=True)
def _clear_settings_cache() -> AsyncIterator[None]:
    """Ensure each test starts and ends with a clean settings cache."""
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def settings() -> Settings:
    return Settings(server_token="test-token", base_url=BASE_URL, read_only=False)


@pytest.fixture
def ro_settings() -> Settings:
    return Settings(server_token="test-token", base_url=BASE_URL, read_only=True)


@pytest.fixture
def mock_api() -> respx.MockRouter:
    with respx.mock(base_url=BASE_URL, assert_all_called=False) as router:
        yield router


@pytest.fixture
async def client(settings: Settings) -> AsyncIterator[Client]:
    async with Client(build_server(settings)) as connected:
        yield connected
