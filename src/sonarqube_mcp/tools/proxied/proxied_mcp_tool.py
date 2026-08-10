# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""ProxiedMcpTool — forwards MCP tool calls to a proxied MCP server.

Ported from:
  tools/proxied/ProxiedMcpTool.java
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

import mcp.types
import structlog

from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result

if TYPE_CHECKING:
    from sonarqube_mcp.client.manager import McpClientManager

logger = structlog.get_logger(__name__)


class ProxiedMcpTool(Tool):
    """Proxies an MCP tool from a remote MCP server.

    Wraps an upstream ``mcp.types.Tool`` definition and forwards ``execute``
    calls via the shared ``McpClientManager``, preserving the original
    tool schema.
    """

    def __init__(
        self,
        server_id: str,
        original_tool_name: str,
        mcp_tool_definition: mcp.types.Tool,
        mcp_client_manager: McpClientManager,
    ) -> None:
        proxy_definition = _create_proxy_definition(mcp_tool_definition)
        super().__init__(proxy_definition, ToolCategory.CAG)
        self._server_id = server_id
        self._original_tool_name = original_tool_name
        self._mcp_client_manager = mcp_client_manager

    @property
    def server_id(self) -> str:
        return self._server_id

    @property
    def original_tool_name(self) -> str:
        return self._original_tool_name

    async def execute(self, arguments: _Arguments) -> _Result:
        try:
            result = await self._mcp_client_manager.execute_tool(
                self._server_id,
                self._original_tool_name,
                arguments.to_map(),
                arguments.get_meta(),
            )
            if result.is_error is True:
                return _Result.failure(_format_content(result.content))
            return _Result(result)
        except Exception as exc:
            error_message = (
                f"Failed to execute proxied tool '{self._original_tool_name}' "
                f"on server '{self._server_id}': {exc}"
            )
            logger.error(error_message, exc_info=exc)
            return _Result.failure(error_message)


def _create_proxy_definition(original_tool: mcp.types.Tool) -> mcp.types.Tool:
    """Build the proxy ``mcp.types.Tool`` from the original tool definition."""
    title = original_tool.title if original_tool.title is not None else original_tool.name
    description = (
        original_tool.description
        if original_tool.description is not None
        else "Proxied MCP tool"
    )
    return mcp.types.Tool(
        name=original_tool.name,
        title=title,
        description=description,
        input_schema=original_tool.input_schema,
        annotations=original_tool.annotations,
    )


def _format_content(content: Any) -> str:
    """Flatten MCP content list to a plain string for error messages."""
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, mcp.types.TextContent):
                parts.append(item.text)
        return "\n".join(parts).strip()
    return str(content)
