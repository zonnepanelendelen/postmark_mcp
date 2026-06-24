"""Happy-path and validation tests for each tool area (in-memory client + respx)."""

from __future__ import annotations

import json

import httpx
import pytest
import respx
from fastmcp import Client
from fastmcp.exceptions import ToolError


def request_json(route: respx.Route) -> object:
    """Return the JSON body of a route's most recent request."""
    return json.loads(route.calls.last.request.content)


# --------------------------------------------------------------------------- email


async def test_send_email_maps_payload_and_prunes_none(
    client: Client, mock_api: respx.MockRouter
) -> None:
    route = mock_api.post("/email").mock(
        return_value=httpx.Response(200, json={"MessageID": "abc", "ErrorCode": 0})
    )
    await client.call_tool(
        "send_email",
        {
            "from_email": "sender@example.com",
            "to": "rcpt@example.com",
            "subject": "Hello",
            "text_body": "Hi there",
            "headers": {"X-Custom": "1"},
        },
    )
    body = request_json(route)
    assert body["From"] == "sender@example.com"
    assert body["To"] == "rcpt@example.com"
    assert body["Subject"] == "Hello"
    assert body["TextBody"] == "Hi there"
    assert body["MessageStream"] == "outbound"
    assert body["Headers"] == [{"Name": "X-Custom", "Value": "1"}]
    # Pruned: HtmlBody, Cc, etc. were never provided.
    assert "HtmlBody" not in body
    assert "Cc" not in body


async def test_send_email_requires_a_body(client: Client) -> None:
    with pytest.raises(ToolError, match="html_body and/or text_body"):
        await client.call_tool(
            "send_email",
            {"from_email": "a@b.com", "to": "c@d.com", "subject": "no body"},
        )


async def test_send_email_with_template_requires_exactly_one_identifier(client: Client) -> None:
    with pytest.raises(ToolError, match="exactly one"):
        await client.call_tool(
            "send_email_with_template",
            {"from_email": "a@b.com", "to": "c@d.com", "template_model": {}},
        )


async def test_send_email_with_template_payload(client: Client, mock_api: respx.MockRouter) -> None:
    route = mock_api.post("/email/withTemplate").mock(
        return_value=httpx.Response(200, json={"MessageID": "x"})
    )
    await client.call_tool(
        "send_email_with_template",
        {
            "from_email": "a@b.com",
            "to": "c@d.com",
            "template_alias": "welcome",
            "template_model": {"name": "Sam"},
        },
    )
    body = request_json(route)
    assert body["TemplateAlias"] == "welcome"
    assert body["TemplateModel"] == {"name": "Sam"}
    assert "TemplateId" not in body


async def test_send_email_batch_posts_raw_array(client: Client, mock_api: respx.MockRouter) -> None:
    route = mock_api.post("/email/batch").mock(
        return_value=httpx.Response(200, json=[{"ErrorCode": 0}])
    )
    await client.call_tool(
        "send_email_batch",
        {"messages": [{"From": "a@b.com", "To": "c@d.com", "TextBody": "x"}]},
    )
    assert request_json(route) == [{"From": "a@b.com", "To": "c@d.com", "TextBody": "x"}]


async def test_send_email_batch_with_templates_wraps_messages(
    client: Client, mock_api: respx.MockRouter
) -> None:
    route = mock_api.post("/email/batchWithTemplates").mock(
        return_value=httpx.Response(200, json=[{"ErrorCode": 0}])
    )
    await client.call_tool(
        "send_email_batch_with_templates",
        {
            "messages": [
                {"From": "a@b.com", "To": "c@d.com", "TemplateAlias": "t", "TemplateModel": {}}
            ]
        },
    )
    assert request_json(route) == {
        "Messages": [
            {"From": "a@b.com", "To": "c@d.com", "TemplateAlias": "t", "TemplateModel": {}}
        ]
    }


async def test_send_email_batch_rejects_too_many(client: Client) -> None:
    with pytest.raises(ToolError, match="500"):
        await client.call_tool("send_email_batch", {"messages": [{"x": 1}] * 501})


# --------------------------------------------------------------------------- templates


async def test_list_templates_passes_params(client: Client, mock_api: respx.MockRouter) -> None:
    route = mock_api.get("/templates").mock(
        return_value=httpx.Response(200, json={"TotalCount": 0, "Templates": []})
    )
    await client.call_tool("list_templates", {"count": 50, "template_type": "Standard"})
    params = dict(route.calls.last.request.url.params)
    assert params["count"] == "50"
    assert params["TemplateType"] == "Standard"


async def test_get_template_uses_path(client: Client, mock_api: respx.MockRouter) -> None:
    route = mock_api.get("/templates/welcome").mock(
        return_value=httpx.Response(200, json={"Alias": "welcome"})
    )
    await client.call_tool("get_template", {"template_id_or_alias": "welcome"})
    assert route.called


async def test_create_template_payload(client: Client, mock_api: respx.MockRouter) -> None:
    route = mock_api.post("/templates").mock(
        return_value=httpx.Response(200, json={"TemplateId": 1})
    )
    await client.call_tool(
        "create_template",
        {"name": "Welcome", "subject": "Hi", "html_body": "<p>hi</p>"},
    )
    body = request_json(route)
    assert body["Name"] == "Welcome"
    assert body["TemplateType"] == "Standard"
    assert body["HtmlBody"] == "<p>hi</p>"


async def test_create_template_requires_body(client: Client) -> None:
    with pytest.raises(ToolError, match="html_body or text_body"):
        await client.call_tool("create_template", {"name": "x", "subject": "y"})


async def test_edit_template_uses_put(client: Client, mock_api: respx.MockRouter) -> None:
    route = mock_api.put("/templates/5").mock(
        return_value=httpx.Response(200, json={"TemplateId": 5})
    )
    await client.call_tool("edit_template", {"template_id_or_alias": "5", "name": "New"})
    assert request_json(route) == {"Name": "New"}


async def test_edit_template_requires_a_field(client: Client) -> None:
    with pytest.raises(ToolError, match="at least one field"):
        await client.call_tool("edit_template", {"template_id_or_alias": "5"})


async def test_delete_template_uses_delete(client: Client, mock_api: respx.MockRouter) -> None:
    route = mock_api.delete("/templates/5").mock(
        return_value=httpx.Response(200, json={"ErrorCode": 0})
    )
    await client.call_tool("delete_template", {"template_id_or_alias": "5"})
    assert route.called


# --------------------------------------------------------------------------- bounces


async def test_get_delivery_stats(client: Client, mock_api: respx.MockRouter) -> None:
    mock_api.get("/deliverystats").mock(return_value=httpx.Response(200, json={"InactiveMails": 2}))
    result = await client.call_tool("get_delivery_stats", {})
    assert result.data == {"InactiveMails": 2}


async def test_list_bounces_maps_type_param(client: Client, mock_api: respx.MockRouter) -> None:
    route = mock_api.get("/bounces").mock(
        return_value=httpx.Response(200, json={"TotalCount": 0, "Bounces": []})
    )
    await client.call_tool("list_bounces", {"bounce_type": "HardBounce", "tag": "welcome"})
    params = dict(route.calls.last.request.url.params)
    assert params["type"] == "HardBounce"
    assert params["tag"] == "welcome"


async def test_activate_bounce_uses_put(client: Client, mock_api: respx.MockRouter) -> None:
    route = mock_api.put("/bounces/99/activate").mock(return_value=httpx.Response(200, json={}))
    await client.call_tool("activate_bounce", {"bounce_id": 99})
    assert route.called


# --------------------------------------------------------------------------- messages / stats


async def test_search_outbound_messages_params(client: Client, mock_api: respx.MockRouter) -> None:
    route = mock_api.get("/messages/outbound").mock(
        return_value=httpx.Response(200, json={"TotalCount": 0, "Messages": []})
    )
    await client.call_tool("search_outbound_messages", {"recipient": "a@b.com"})
    assert dict(route.calls.last.request.url.params)["recipient"] == "a@b.com"


async def test_get_outbound_overview_params(client: Client, mock_api: respx.MockRouter) -> None:
    route = mock_api.get("/stats/outbound").mock(return_value=httpx.Response(200, json={"Sent": 1}))
    await client.call_tool("get_outbound_overview", {"fromdate": "2026-01-01", "tag": "t"})
    params = dict(route.calls.last.request.url.params)
    assert params == {"fromdate": "2026-01-01", "tag": "t"}


# --------------------------------------------------------------------------- suppressions


async def test_create_suppressions_builds_array(client: Client, mock_api: respx.MockRouter) -> None:
    route = mock_api.post("/message-streams/outbound/suppressions").mock(
        return_value=httpx.Response(200, json={"Suppressions": []})
    )
    await client.call_tool("create_suppressions", {"email_addresses": ["a@b.com", "c@d.com"]})
    assert request_json(route) == {
        "Suppressions": [{"EmailAddress": "a@b.com"}, {"EmailAddress": "c@d.com"}]
    }


async def test_delete_suppressions_uses_delete_path(
    client: Client, mock_api: respx.MockRouter
) -> None:
    route = mock_api.post("/message-streams/broadcast/suppressions/delete").mock(
        return_value=httpx.Response(200, json={"Suppressions": []})
    )
    await client.call_tool(
        "delete_suppressions", {"email_addresses": ["a@b.com"], "stream_id": "broadcast"}
    )
    assert route.called


async def test_create_suppressions_rejects_too_many(client: Client) -> None:
    with pytest.raises(ToolError, match="50"):
        await client.call_tool(
            "create_suppressions", {"email_addresses": [f"u{i}@x.com" for i in range(51)]}
        )
