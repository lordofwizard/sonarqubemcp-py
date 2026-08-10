# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""SystemPingTool.

Ported from:
  tools/system/SystemPingTool.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder
from sonarqube_mcp.tools.system.responses import SystemPingToolResponse


class SystemPingTool(Tool):
    """Ping the SonarQube Server system to check if it is alive."""

    TOOL_NAME: str = "ping_system"

    def __init__(self, server_api_provider: ServerApiProvider) -> None:
        definition = (
            SchemaToolBuilder.for_output(SystemPingToolResponse)
            .set_name(self.TOOL_NAME)
            .set_title("Ping SonarQube Server System")
            .set_description(
                "Ping the SonarQube Server system to check if it's alive. "
                "Returns 'pong' as plain text."
            )
            .set_read_only_hint()
            .build()
        )
        super().__init__(definition, ToolCategory.SYSTEM)
        self._server_api_provider = server_api_provider

    async def execute(self, arguments: _Arguments) -> _Result:
        api = await self._server_api_provider.get()
        response_text = await api.system_api().get_ping()
        tool_response = SystemPingToolResponse(response=response_text)
        return _Result.success(tool_response)
