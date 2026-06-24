"""Tests for the PostmarkClient HTTP wrapper and error mapping."""

from __future__ import annotations

from collections.abc import AsyncIterator

import httpx
import pytest
import respx
from fastmcp.exceptions import ToolError

from postmark_mcp.client import PostmarkClient

BASE_URL = "https://api.postmarkapp.com"


@pytest.fixture
async def pm() -> AsyncIterator[PostmarkClient]:
    pm = PostmarkClient(token="tok", base_url=BASE_URL, timeout=5.0)
    try:
        yield pm
    finally:
        await pm.aclose()


async def test_get_sends_token_header(pm: PostmarkClient, mock_api: respx.MockRouter) -> None:
    route = mock_api.get("/deliverystats").mock(return_value=httpx.Response(200, json={"a": 1}))
    result = await pm.get("/deliverystats")
    assert result == {"a": 1}
    assert route.calls.last.request.headers["X-Postmark-Server-Token"] == "tok"
    assert route.calls.last.request.headers["Accept"] == "application/json"


async def test_get_passes_query_params(pm: PostmarkClient, mock_api: respx.MockRouter) -> None:
    route = mock_api.get("/bounces").mock(return_value=httpx.Response(200, json={"TotalCount": 0}))
    await pm.get("/bounces", params={"count": 100, "offset": 0})
    assert dict(route.calls.last.request.url.params) == {"count": "100", "offset": "0"}


async def test_empty_body_returns_empty_dict(
    pm: PostmarkClient, mock_api: respx.MockRouter
) -> None:
    mock_api.put("/bounces/42/activate").mock(return_value=httpx.Response(200))
    assert await pm.put("/bounces/42/activate") == {}


async def test_422_maps_to_toolerror_with_message(
    pm: PostmarkClient, mock_api: respx.MockRouter
) -> None:
    mock_api.post("/email").mock(
        return_value=httpx.Response(422, json={"ErrorCode": 300, "Message": "Invalid 'From'."})
    )
    with pytest.raises(ToolError) as exc:
        await pm.post("/email", json={})
    assert "ErrorCode 300" in str(exc.value)
    assert "Invalid 'From'." in str(exc.value)


async def test_401_mentions_token(pm: PostmarkClient, mock_api: respx.MockRouter) -> None:
    mock_api.get("/deliverystats").mock(
        return_value=httpx.Response(401, json={"ErrorCode": 10, "Message": "Bad token"})
    )
    with pytest.raises(ToolError) as exc:
        await pm.get("/deliverystats")
    assert "POSTMARK_SERVER_TOKEN" in str(exc.value)


async def test_429_mentions_rate_limit(pm: PostmarkClient, mock_api: respx.MockRouter) -> None:
    mock_api.get("/deliverystats").mock(return_value=httpx.Response(429, text="slow down"))
    with pytest.raises(ToolError) as exc:
        await pm.get("/deliverystats")
    assert "rate limit" in str(exc.value).lower()


async def test_timeout_maps_to_toolerror(pm: PostmarkClient, mock_api: respx.MockRouter) -> None:
    mock_api.get("/deliverystats").mock(side_effect=httpx.ConnectTimeout("timed out"))
    with pytest.raises(ToolError) as exc:
        await pm.get("/deliverystats")
    assert "timed out" in str(exc.value).lower()
