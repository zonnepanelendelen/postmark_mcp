"""Thin async HTTP wrapper around the Postmark REST API.

A single :class:`PostmarkClient` (and its underlying ``httpx.AsyncClient``) is created on
server startup and shared by every tool via the FastMCP lifespan context. All non-2xx
responses and transport failures are mapped to :class:`fastmcp.exceptions.ToolError` so the
message reaches the MCP client even when ``mask_error_details`` is enabled.
"""

from __future__ import annotations

from typing import Any

import httpx
from fastmcp.exceptions import ToolError

JSON = dict[str, Any] | list[Any]


class PostmarkClient:
    """Async client for Postmark, authenticating with a server token."""

    def __init__(self, token: str, base_url: str, timeout: float) -> None:
        self._http = httpx.AsyncClient(
            base_url=base_url,
            timeout=timeout,
            headers={
                "X-Postmark-Server-Token": token,
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
        )

    async def aclose(self) -> None:
        await self._http.aclose()

    async def get(self, path: str, *, params: dict[str, Any] | None = None) -> JSON:
        return await self._request("GET", path, params=params)

    async def post(self, path: str, *, json: JSON | None = None) -> JSON:
        return await self._request("POST", path, json=json)

    async def put(self, path: str, *, json: JSON | None = None) -> JSON:
        return await self._request("PUT", path, json=json)

    async def delete(self, path: str) -> JSON:
        return await self._request("DELETE", path)

    async def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json: JSON | None = None,
    ) -> JSON:
        try:
            response = await self._http.request(method, path, params=params, json=json)
        except httpx.TimeoutException as exc:
            raise ToolError(
                f"Postmark request timed out after the configured timeout: {exc}"
            ) from exc
        except httpx.HTTPError as exc:
            raise ToolError(f"Could not reach the Postmark API: {exc}") from exc
        return self._handle(response)

    @staticmethod
    def _handle(response: httpx.Response) -> JSON:
        """Return parsed JSON, or raise :class:`ToolError` describing a Postmark failure.

        Note: batch send endpoints return HTTP 200 even when individual messages fail; each
        element of the returned array carries its own ``ErrorCode``/``Message``. This method
        only inspects the HTTP status, so batch tools return the raw array unchanged and the
        caller is responsible for checking per-message status.
        """
        if response.status_code >= 400:
            detail = ""
            try:
                body = response.json()
                if isinstance(body, dict) and "Message" in body:
                    detail = f" (ErrorCode {body.get('ErrorCode')}): {body['Message']}"
                else:
                    detail = f": {response.text[:500]}"
            except ValueError:
                detail = f": {response.text[:500]}" if response.text else ""

            if response.status_code == 401:
                raise ToolError(
                    "Postmark authentication failed — check POSTMARK_SERVER_TOKEN." + detail
                )
            if response.status_code == 422:
                raise ToolError("Postmark rejected the request (validation error)." + detail)
            if response.status_code == 429:
                raise ToolError("Postmark rate limit exceeded — retry later." + detail)
            raise ToolError(f"Postmark API error (HTTP {response.status_code})." + detail)

        if not response.content:
            return {}
        return response.json()
