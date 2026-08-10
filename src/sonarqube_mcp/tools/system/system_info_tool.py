# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""SystemInfoTool.

Ported from:
  tools/system/SystemInfoTool.java
"""
from __future__ import annotations

from typing import Any

from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.serverapi.system.responses import InfoResponse
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder
from sonarqube_mcp.tools.system.responses import SystemInfoSection, SystemInfoToolResponse


class SystemInfoTool(Tool):
    """Get detailed information about SonarQube Server system configuration."""

    TOOL_NAME: str = "get_system_info"

    def __init__(self, server_api_provider: ServerApiProvider) -> None:
        definition = (
            SchemaToolBuilder.for_output(SystemInfoToolResponse)
            .set_name(self.TOOL_NAME)
            .set_title("Get SonarQube System Information")
            .set_description(
                "Get detailed information about SonarQube Server system configuration including JVM state, "
                "database, search indexes, and settings. Requires 'Administer' permissions."
            )
            .set_read_only_hint()
            .build()
        )
        super().__init__(definition, ToolCategory.SYSTEM)
        self._server_api_provider = server_api_provider

    async def execute(self, arguments: _Arguments) -> _Result:
        api = await self._server_api_provider.get()
        response = await api.system_api().get_info()
        tool_response = _build_structured_content(response)
        return _Result.success(tool_response)


def _build_structured_content(response: InfoResponse) -> SystemInfoToolResponse:
    sections: list[SystemInfoSection] = []

    _add_section(sections, "System", response.system)
    _add_section(sections, "Database", response.database)
    _add_section(sections, "Bundled Plugins", response.bundled)
    _add_section(sections, "Installed Plugins", response.plugins)
    _add_section(sections, "Web JVM State", response.web_jvm_state)
    _add_section(sections, "Web Database Connection", response.web_database_connection)
    _add_section(sections, "Web Logging", response.web_logging)
    _add_section(sections, "Compute Engine Tasks", response.compute_engine_tasks)
    _add_section(sections, "Compute Engine JVM State", response.compute_engine_jvm_state)
    _add_section(sections, "Compute Engine Database Connection", response.compute_engine_database_connection)
    _add_section(sections, "Compute Engine Logging", response.compute_engine_logging)
    _add_section(sections, "Search State", response.search_state)
    _add_section(sections, "Search Indexes", response.search_indexes)
    _add_section(sections, "ALMs", response.alms)
    _add_section(sections, "Server Push Connections", response.server_push_connections)
    _add_section(sections, "Settings", response.settings)

    return SystemInfoToolResponse(sections=sections)


def _add_section(
    sections: list[SystemInfoSection],
    name: str,
    attributes: dict[str, Any] | None,
) -> None:
    if attributes:
        sections.append(SystemInfoSection(name=name, attributes=attributes))
