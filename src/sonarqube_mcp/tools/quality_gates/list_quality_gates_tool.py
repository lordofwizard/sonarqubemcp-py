# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""ListQualityGatesTool.

Ported from:
  tools/qualitygates/ListQualityGatesTool.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.serverapi.quality_gates.responses import ListResponse
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.quality_gates.responses import (
    ListQualityGatesToolResponse,
    ListQualityGatesToolResponseCondition,
    ListQualityGatesToolResponseQualityGate,
)
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder


class ListQualityGatesTool(Tool):
    """List all quality gates."""

    TOOL_NAME: str = "list_quality_gates"

    def __init__(self, server_api_provider: ServerApiProvider) -> None:
        definition = (
            SchemaToolBuilder.for_output(ListQualityGatesToolResponse)
            .set_name(self.TOOL_NAME)
            .set_title("List SonarQube Quality Gates")
            .set_description("List all quality gates.")
            .set_read_only_hint()
            .build()
        )
        super().__init__(definition, ToolCategory.QUALITY_GATES)
        self._server_api_provider = server_api_provider

    async def execute(self, arguments: _Arguments) -> _Result:
        server_api = await self._server_api_provider.get()
        response = await server_api.quality_gates_api().list()
        tool_response = _build_structured_content(response)
        return _Result.success(tool_response)


def _build_structured_content(response: ListResponse) -> ListQualityGatesToolResponse:
    quality_gates = [
        ListQualityGatesToolResponseQualityGate(
            id=gate.id,
            name=gate.name,
            isDefault=gate.is_default,
            isBuiltIn=gate.is_built_in,
            conditions=(
                [
                    ListQualityGatesToolResponseCondition(
                        metric=c.metric,
                        op=c.op,
                        error=c.error,
                    )
                    for c in gate.conditions
                ]
                if gate.conditions is not None
                else None
            ),
            caycStatus=gate.cayc_status,
            hasStandardConditions=gate.has_standard_conditions,
            hasMQRConditions=gate.has_mqr_conditions,
            isAiCodeSupported=gate.is_ai_code_supported,
        )
        for gate in response.qualitygates
    ]
    return ListQualityGatesToolResponse(qualityGates=quality_gates)
