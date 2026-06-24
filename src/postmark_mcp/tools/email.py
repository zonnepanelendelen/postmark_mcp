"""Email-sending tools. Every tool here is a mutation (sends real email)."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from fastmcp import Context, FastMCP
from fastmcp.exceptions import ToolError
from pydantic import Field

from ._common import (
    WRITE_TAGS,
    get_client,
    prune_none,
    to_postmark_headers,
    write_annotations,
)

TrackLinks = Literal["None", "HtmlAndText", "HtmlOnly", "TextOnly"]


def register(mcp: FastMCP) -> None:
    @mcp.tool(tags=WRITE_TAGS, annotations=write_annotations("Send Email"))
    async def send_email(
        ctx: Context,
        from_email: Annotated[
            str, Field(description="Sender address; must be a verified Postmark sender signature.")
        ],
        to: Annotated[str, Field(description="Recipient address(es), comma-separated, up to 50.")],
        subject: Annotated[str, Field(description="Email subject line.")],
        html_body: Annotated[
            str | None, Field(description="HTML body. Provide html_body and/or text_body.")
        ] = None,
        text_body: Annotated[str | None, Field(description="Plain-text body.")] = None,
        cc: str | None = None,
        bcc: str | None = None,
        reply_to: Annotated[str | None, Field(description="Reply-To address.")] = None,
        tag: Annotated[str | None, Field(description="Tag for categorizing the message.")] = None,
        message_stream: Annotated[
            str, Field(description="Message stream ID. Defaults to 'outbound'.")
        ] = "outbound",
        track_opens: bool | None = None,
        track_links: TrackLinks | None = None,
        metadata: Annotated[
            dict[str, str] | None, Field(description="Arbitrary key/value metadata.")
        ] = None,
        headers: Annotated[
            dict[str, str] | None, Field(description="Custom email headers as name/value pairs.")
        ] = None,
    ) -> dict[str, Any]:
        """Send a single email with content supplied directly.

        Requires html_body and/or text_body. BLOCKED in read-only mode.
        """
        if not html_body and not text_body:
            raise ToolError("Provide html_body and/or text_body.")
        payload = prune_none(
            {
                "From": from_email,
                "To": to,
                "Cc": cc,
                "Bcc": bcc,
                "Subject": subject,
                "HtmlBody": html_body,
                "TextBody": text_body,
                "ReplyTo": reply_to,
                "Tag": tag,
                "MessageStream": message_stream,
                "TrackOpens": track_opens,
                "TrackLinks": track_links,
                "Metadata": metadata,
                "Headers": to_postmark_headers(headers),
            }
        )
        return await get_client(ctx).post("/email", json=payload)

    @mcp.tool(tags=WRITE_TAGS, annotations=write_annotations("Send Email With Template"))
    async def send_email_with_template(
        ctx: Context,
        from_email: Annotated[str, Field(description="Verified sender signature address.")],
        to: Annotated[str, Field(description="Recipient address(es), comma-separated, up to 50.")],
        template_model: Annotated[
            dict[str, Any], Field(description="Data substituted into the template's placeholders.")
        ],
        template_id: Annotated[
            int | None, Field(description="Numeric template ID (provide this OR template_alias).")
        ] = None,
        template_alias: Annotated[
            str | None, Field(description="Template alias (provide this OR template_id).")
        ] = None,
        cc: str | None = None,
        bcc: str | None = None,
        reply_to: str | None = None,
        tag: str | None = None,
        message_stream: str = "outbound",
        inline_css: bool | None = None,
        track_opens: bool | None = None,
        track_links: TrackLinks | None = None,
        metadata: dict[str, str] | None = None,
        headers: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """Send a single email rendered from a stored template.

        Provide exactly one of template_id or template_alias. The subject comes from the
        template. BLOCKED in read-only mode.
        """
        if (template_id is None) == (template_alias is None):
            raise ToolError("Provide exactly one of template_id or template_alias.")
        payload = prune_none(
            {
                "From": from_email,
                "To": to,
                "Cc": cc,
                "Bcc": bcc,
                "TemplateId": template_id,
                "TemplateAlias": template_alias,
                "TemplateModel": template_model,
                "InlineCss": inline_css,
                "ReplyTo": reply_to,
                "Tag": tag,
                "MessageStream": message_stream,
                "TrackOpens": track_opens,
                "TrackLinks": track_links,
                "Metadata": metadata,
                "Headers": to_postmark_headers(headers),
            }
        )
        return await get_client(ctx).post("/email/withTemplate", json=payload)

    @mcp.tool(tags=WRITE_TAGS, annotations=write_annotations("Send Email Batch"))
    async def send_email_batch(
        ctx: Context,
        messages: Annotated[
            list[dict[str, Any]],
            Field(
                description=(
                    "Up to 500 message objects. Each uses Postmark field names: From, To, "
                    "Subject, HtmlBody/TextBody, Cc, Bcc, ReplyTo, Tag, MessageStream, etc."
                )
            ),
        ],
    ) -> list[dict[str, Any]]:
        """Send up to 500 individually-composed emails in one request.

        Returns one result per message; Postmark returns HTTP 200 even when individual
        messages fail, so inspect each element's ErrorCode/Message. BLOCKED in read-only mode.
        """
        if not messages:
            raise ToolError("messages must contain at least one message.")
        if len(messages) > 500:
            raise ToolError("messages cannot exceed 500 per batch.")
        return await get_client(ctx).post("/email/batch", json=messages)

    @mcp.tool(tags=WRITE_TAGS, annotations=write_annotations("Send Email Batch With Templates"))
    async def send_email_batch_with_templates(
        ctx: Context,
        messages: Annotated[
            list[dict[str, Any]],
            Field(
                description=(
                    "Up to 500 message objects, each with TemplateId or TemplateAlias plus "
                    "TemplateModel, and From/To (Postmark field names)."
                )
            ),
        ],
    ) -> list[dict[str, Any]]:
        """Send up to 500 template-rendered emails in one request.

        Returns one result per message (inspect each element's ErrorCode/Message).
        BLOCKED in read-only mode.
        """
        if not messages:
            raise ToolError("messages must contain at least one message.")
        if len(messages) > 500:
            raise ToolError("messages cannot exceed 500 per batch.")
        return await get_client(ctx).post("/email/batchWithTemplates", json={"Messages": messages})
