# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""SystemStatusTool.

Ported from:
  tools/system/SystemStatusTool.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder
from sonarqube_mcp.tools.system.responses import SystemStatusToolResponse


def _get_status_description(status: str) -> str:
    descriptions: dict[str, str] = {
        "STARTING": (
            "SonarQube Server Web Server is up and serving some Web Services "
            "but initialization is still ongoing"
        ),
        "UP": "SonarQube Server instance is up and running",
        "DOWN": (
            "SonarQube Server instance is up but not running because migration "
            "has failed or some other reason"
        ),
        "RESTARTING": "SonarQube Server instance is still up but a restart has been requested",
        "DB_MIGRATION_NEEDED": "Database migration is required",
        "DB_MIGRATION_RUNNING": "DB migration is running",
    }
    return descriptions.get(status, "Unknown status")


class SystemStatusTool(Tool):
    """Get state information about SonarQube Server."""

    TOOL_NAME: str = "get_system_status"

    def __init__(self, server_api_provider: ServerApiProvider) -> None:
        definition = (
            SchemaToolBuilder.for_output(SystemStatusToolResponse)
            .set_name(self.TOOL_NAME)
            .set_title("Get SonarQube System Status")
            .set_description(
                "Get state information about SonarQube Server. Returns status "
                "(STARTING, UP, DOWN, RESTARTING, DB_MIGRATION_NEEDED, DB_MIGRATION_RUNNING), "
                "version, and id."
            )
            .set_read_only_hint()
            .build()
        )
        super().__init__(definition, ToolCategory.SYSTEM)
        self._server_api_provider = server_api_provider

    async def execute(self, arguments: _Arguments) -> _Result:
        api = await self._server_api_provider.get()
        response = await api.system_api().get_status()
        tool_response = SystemStatusToolResponse(
            status=response.status,
            description=_get_status_description(response.status),
            id=response.id,
            version=response.version,
        )
        return _Result.success(tool_response)
