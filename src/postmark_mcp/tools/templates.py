"""Template management tools (read + write)."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from fastmcp import Context, FastMCP
from fastmcp.exceptions import ToolError
from pydantic import Field

from ._common import WRITE_TAGS, get_client, prune_none, read_annotations, write_annotations

TemplateType = Literal["Standard", "Layout"]


def register(mcp: FastMCP) -> None:
    @mcp.tool(annotations=read_annotations("List Templates"))
    async def list_templates(
        ctx: Context,
        count: Annotated[
            int, Field(ge=1, le=500, description="Templates per page (max 500).")
        ] = 100,
        offset: Annotated[int, Field(ge=0, description="Number of templates to skip.")] = 0,
        template_type: Annotated[
            Literal["Standard", "Layout", "All"] | None,
            Field(description="Filter by template type."),
        ] = None,
        layout_template: Annotated[
            str | None, Field(description="Filter to templates using this layout alias.")
        ] = None,
    ) -> dict[str, Any]:
        """List templates and layouts on the server (paginated)."""
        params = prune_none(
            {
                "count": count,
                "offset": offset,
                "TemplateType": template_type,
                "LayoutTemplate": layout_template,
            }
        )
        return await get_client(ctx).get("/templates", params=params)

    @mcp.tool(annotations=read_annotations("Get Template"))
    async def get_template(
        ctx: Context,
        template_id_or_alias: Annotated[str, Field(description="Numeric template ID or alias.")],
    ) -> dict[str, Any]:
        """Fetch a single template's full details by ID or alias."""
        return await get_client(ctx).get(f"/templates/{template_id_or_alias}")

    @mcp.tool(annotations=read_annotations("Validate Template"))
    async def validate_template(
        ctx: Context,
        subject: str | None = None,
        html_body: str | None = None,
        text_body: str | None = None,
        test_render_model: Annotated[
            dict[str, Any] | None, Field(description="Sample data to render the template with.")
        ] = None,
        template_type: TemplateType | None = None,
        inline_css_for_html_test_render: bool | None = None,
        layout_template: str | None = None,
    ) -> dict[str, Any]:
        """Validate and render-preview template content. Persists nothing (safe to run).

        Provide at least one of subject, html_body, or text_body.
        """
        if not any([subject, html_body, text_body]):
            raise ToolError("Provide at least one of subject, html_body, or text_body.")
        payload = prune_none(
            {
                "Subject": subject,
                "HtmlBody": html_body,
                "TextBody": text_body,
                "TestRenderModel": test_render_model,
                "TemplateType": template_type,
                "InlineCssForHtmlTestRender": inline_css_for_html_test_render,
                "LayoutTemplate": layout_template,
            }
        )
        return await get_client(ctx).post("/templates/validate", json=payload)

    @mcp.tool(tags=WRITE_TAGS, annotations=write_annotations("Create Template", destructive=False))
    async def create_template(
        ctx: Context,
        name: Annotated[str, Field(description="Template name.")],
        subject: Annotated[
            str | None, Field(description="Subject (required for Standard templates).")
        ] = None,
        html_body: str | None = None,
        text_body: str | None = None,
        alias: Annotated[str | None, Field(description="Unique template alias.")] = None,
        template_type: TemplateType = "Standard",
        layout_template: str | None = None,
    ) -> dict[str, Any]:
        """Create a new template or layout. BLOCKED in read-only mode.

        Provide at least one of html_body or text_body.
        """
        if not html_body and not text_body:
            raise ToolError("Provide at least one of html_body or text_body.")
        payload = prune_none(
            {
                "Name": name,
                "Subject": subject,
                "HtmlBody": html_body,
                "TextBody": text_body,
                "Alias": alias,
                "TemplateType": template_type,
                "LayoutTemplate": layout_template,
            }
        )
        return await get_client(ctx).post("/templates", json=payload)

    @mcp.tool(tags=WRITE_TAGS, annotations=write_annotations("Edit Template"))
    async def edit_template(
        ctx: Context,
        template_id_or_alias: Annotated[str, Field(description="Numeric template ID or alias.")],
        name: str | None = None,
        subject: str | None = None,
        html_body: str | None = None,
        text_body: str | None = None,
        alias: str | None = None,
        layout_template: str | None = None,
    ) -> dict[str, Any]:
        """Update an existing template. Only provided fields change. BLOCKED in read-only mode."""
        payload = prune_none(
            {
                "Name": name,
                "Subject": subject,
                "HtmlBody": html_body,
                "TextBody": text_body,
                "Alias": alias,
                "LayoutTemplate": layout_template,
            }
        )
        if not payload:
            raise ToolError("Provide at least one field to update.")
        return await get_client(ctx).put(f"/templates/{template_id_or_alias}", json=payload)

    @mcp.tool(tags=WRITE_TAGS, annotations=write_annotations("Delete Template"))
    async def delete_template(
        ctx: Context,
        template_id_or_alias: Annotated[str, Field(description="Numeric template ID or alias.")],
    ) -> dict[str, Any]:
        """Permanently delete a template by ID or alias. BLOCKED in read-only mode."""
        return await get_client(ctx).delete(f"/templates/{template_id_or_alias}")
