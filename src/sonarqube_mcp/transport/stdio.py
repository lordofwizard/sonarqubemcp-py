# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Stdio transport — wraps mcp.server.stdio.stdio_server() + mcp.server.Server.

Mirrors StdioServerTransportProvider.java (the Java version reads stdin/stdout
via a custom implementation; we delegate entirely to the official Python MCP SDK
which provides the same protocol behaviour).

Usage::

    await run_stdio_server(tools, executor, config)
"""
from __future__ import annotations

import logging

from mcp.server import InitializationOptions, NotificationOptions, Server
from mcp.server.stdio import stdio_server
from mcp.types import (
    CallToolRequest,
    CallToolRequestParams,
    CallToolResult,
    ListToolsResult,
    PaginatedRequestParams,
    TextContent,
)

from sonarqube_mcp.config import McpServerLaunchConfiguration
from sonarqube_mcp.tools.base import Tool
from sonarqube_mcp.tools.executor import ToolExecutor

logger = logging.getLogger(__name__)


def _build_mcp_server(
    tools: list[Tool],
    executor: ToolExecutor,
    config: McpServerLaunchConfiguration,
) -> Server[None]:
    """Build and return a configured mcp.server.Server instance."""
    tool_map: dict[str, Tool] = {t.definition.name: t for t in tools}

    server: Server[None] = Server(
        name=config.app_name,
        version=config.app_version,
    )

    async def _list_tools(
        ctx: object,
        params: PaginatedRequestParams | None,
    ) -> ListToolsResult:
        return ListToolsResult(tools=[t.definition for t in tools])

    async def _call_tool(
        ctx: object,
        params: object,
    ) -> CallToolResult:
        # params is CallToolRequestParams when called from SDK
        if not hasattr(params, "name"):
            return CallToolResult(
                content=[TextContent(type="text", text="Invalid tool call")],
                is_error=True,
            )
        name: str = params.name
        arguments: dict[str, object] = getattr(params, "arguments", None) or {}

        tool = tool_map.get(name)
        if tool is None:
            return CallToolResult(
                content=[TextContent(type="text", text=f"Unknown tool: {name}")],
                is_error=True,
            )

        # Build a minimal CallToolRequest for the executor
        mcp_request = CallToolRequest(
            method="tools/call",
            params=CallToolRequestParams(name=name, arguments=arguments),
        )
        return await executor.execute(tool, mcp_request)

    server.add_request_handler(
        "tools/list",
        PaginatedRequestParams,
        _list_tools,
    )
    server.add_request_handler(
        "tools/call",
        CallToolRequestParams,
        _call_tool,
    )

    return server


async def run_stdio_server(
    tools: list[Tool],
    executor: ToolExecutor,
    config: McpServerLaunchConfiguration,
) -> None:
    """Run the MCP server over stdio until stdin closes.

    Uses the official Python MCP SDK's ``stdio_server()`` context manager
    (``mcp.server.stdio.stdio_server``) which redirects fd-0/fd-1 cleanly.
    """
    logger.info("Starting MCP stdio server (version %s)", config.app_version)

    server = _build_mcp_server(tools, executor, config)
    init_options: InitializationOptions = server.create_initialization_options(
        notification_options=NotificationOptions(),
    )

    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, init_options)

    logger.info("MCP stdio server stopped")


__all__ = ["run_stdio_server"]
