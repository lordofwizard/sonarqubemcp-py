# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Per-request tool filtering — mirrors PerRequestToolFilteringHandler.java.

Given a list of all enabled Tool objects and a TransportContext for this
request, returns the subset visible to the caller.

Rules (same as Java):
- PROJECTS category is always allowed regardless of the requested toolsets.
- If TransportContext.toolsets is empty/default, category filtering is skipped.
- If TransportContext.read_only is True, only tools annotated readOnlyHint=True
  are included.
- Each tool may further gate itself via tool.is_enabled_for(ctx).
"""
from __future__ import annotations

import logging

from mcp.types import Tool as McpTool

from sonarqube_mcp.tools.base import Tool, ToolCategory
from sonarqube_mcp.transport.context import TransportContext

logger = logging.getLogger(__name__)


def filter_tools_for_request(
    all_tools: list[Tool],
    ctx: TransportContext,
) -> list[McpTool]:
    """Return the MCP tool definitions visible for *ctx*.

    Parameters
    ----------
    all_tools:
        Full list of server-level enabled Tool instances (already narrowed by
        server-startup SONARQUBE_TOOLSETS / SONARQUBE_READ_ONLY env vars).
    ctx:
        Per-request transport context.

    Returns
    -------
    list[McpTool]
        MCP tool definition objects to include in tools/list for this request.
    """
    result: list[McpTool] = []
    for tool in all_tools:
        if not _is_category_allowed(tool, ctx.toolsets):
            continue
        if not tool.is_enabled_for(ctx):
            continue
        defn = tool.definition
        if ctx.read_only:
            annotations = defn.annotations
            if annotations is None or not annotations.read_only_hint:
                continue
        result.append(defn)
    return result


def is_tool_allowed_for_request(
    tool_name: str,
    all_tools: list[Tool],
    ctx: TransportContext,
) -> bool:
    """Return True when *tool_name* is in the filtered visible set for *ctx*."""
    return any(t.name == tool_name for t in filter_tools_for_request(all_tools, ctx))


def _is_category_allowed(tool: Tool, toolsets: set[ToolCategory]) -> bool:
    """PROJECTS is always visible; otherwise check the requested toolsets."""
    if tool.category == ToolCategory.PROJECTS:
        return True
    # An empty/default toolset set is treated as "all allowed"
    if not toolsets:
        return True
    return tool.category in toolsets


__all__ = ["filter_tools_for_request", "is_tool_allowed_for_request"]
