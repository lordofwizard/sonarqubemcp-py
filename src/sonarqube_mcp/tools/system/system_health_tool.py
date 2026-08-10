# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""SystemHealthTool.

Ported from:
  tools/system/SystemHealthTool.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.serverapi.system.responses import HealthResponse
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder
from sonarqube_mcp.tools.system.responses import (
    SystemHealthCause,
    SystemHealthNode,
    SystemHealthToolResponse,
)


class SystemHealthTool(Tool):
    """Get the health status of a SonarQube Server instance."""

    TOOL_NAME: str = "get_system_health"

    def __init__(self, server_api_provider: ServerApiProvider) -> None:
        definition = (
            SchemaToolBuilder.for_output(SystemHealthToolResponse)
            .set_name(self.TOOL_NAME)
            .set_title("Get SonarQube System Health")
            .set_description(
                "Get the health status of SonarQube Server instance. Returns GREEN (fully operational), "
                "YELLOW (usable but needs attention), or RED (not operational)."
            )
            .set_read_only_hint()
            .build()
        )
        super().__init__(definition, ToolCategory.SYSTEM)
        self._server_api_provider = server_api_provider

    async def execute(self, arguments: _Arguments) -> _Result:
        api = await self._server_api_provider.get()
        response = await api.system_api().get_health()
        tool_response = _build_structured_content(response)
        return _Result.success(tool_response)


def _build_structured_content(response: HealthResponse) -> SystemHealthToolResponse:
    causes: list[SystemHealthCause] | None = None
    if response.causes:
        causes = [SystemHealthCause(message=c.message) for c in response.causes]

    nodes: list[SystemHealthNode] | None = None
    if response.nodes:
        node_list: list[SystemHealthNode] = []
        for node in response.nodes:
            node_causes: list[SystemHealthCause] | None = None
            if node.causes:
                node_causes = [SystemHealthCause(message=c.message) for c in node.causes]
            node_list.append(
                SystemHealthNode(
                    name=node.name,
                    type=node.type,
                    health=node.health,
                    host=node.host,
                    port=node.port,
                    startedAt=node.started_at,
                    causes=node_causes,
                )
            )
        nodes = node_list

    return SystemHealthToolResponse(health=response.health, causes=causes, nodes=nodes)
