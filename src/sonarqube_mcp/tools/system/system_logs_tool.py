# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""SystemLogsTool.

Ported from:
  tools/system/SystemLogsTool.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder
from sonarqube_mcp.tools.system.responses import SystemLogsToolResponse

_VALID_LOG_NAMES: list[str] = ["access", "app", "ce", "deprecation", "es", "web"]


class SystemLogsTool(Tool):
    """Get SonarQube Server system logs in plain-text format."""

    TOOL_NAME: str = "get_system_logs"
    NAME_PROPERTY: str = "name"

    def __init__(self, server_api_provider: ServerApiProvider) -> None:
        definition = (
            SchemaToolBuilder.for_output(SystemLogsToolResponse)
            .set_name(self.TOOL_NAME)
            .set_title("Get SonarQube System Logs")
            .set_description(
                "Get SonarQube Server system logs in plain-text format. "
                "Requires system administration permission."
            )
            .add_enum_property(
                self.NAME_PROPERTY,
                _VALID_LOG_NAMES,
                "Name of the logs to get. Default: app",
            )
            .set_read_only_hint()
            .build()
        )
        super().__init__(definition, ToolCategory.SYSTEM)
        self._server_api_provider = server_api_provider

    async def execute(self, arguments: _Arguments) -> _Result:
        log_name = arguments.get_enum_or_default(
            self.NAME_PROPERTY, _VALID_LOG_NAMES, "app"
        )
        api = await self._server_api_provider.get()
        logs = await api.system_api().get_logs(log_name)
        content = logs if (logs and logs.strip()) else "No logs available."
        response = SystemLogsToolResponse(logType=log_name, content=content)
        return _Result.success(response)
