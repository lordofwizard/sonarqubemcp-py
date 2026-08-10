# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""ToggleAutomaticAnalysisTool.

Ported from:
  tools/analysis/ToggleAutomaticAnalysisTool.java

This tool delegates to SonarQube for IDE via the SonarQubeIdeBridgeClient.
"""
from __future__ import annotations

from sonarqube_mcp.bridge.ide_bridge import SonarQubeIdeBridgeClient
from sonarqube_mcp.tools.analysis.responses import ToggleAutomaticAnalysisToolResponse
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder


class ToggleAutomaticAnalysisTool(Tool):
    """Enable or disable SonarQube for IDE automatic analysis."""

    TOOL_NAME: str = "toggle_automatic_analysis"
    ENABLED_PROPERTY: str = "enabled"

    def __init__(self, bridge_client: SonarQubeIdeBridgeClient) -> None:
        definition = (
            SchemaToolBuilder.for_output(ToggleAutomaticAnalysisToolResponse)
            .set_name(self.TOOL_NAME)
            .set_title("Toggle SonarQube for IDE Automatic Analysis")
            .set_description(
                "Enable or disable SonarQube for IDE automatic analysis. "
                "When enabled, SonarQube for IDE will automatically analyze files as they are "
                "modified in the working directory. "
                "When disabled, automatic analysis is turned off."
            )
            .add_boolean_property(
                self.ENABLED_PROPERTY,
                "Enable or disable the automatic analysis",
            )
            .build()
        )
        super().__init__(definition, ToolCategory.ANALYSIS)
        self._bridge_client = bridge_client

    async def execute(self, arguments: _Arguments) -> _Result:
        if not await self._bridge_client.is_available():
            return _Result.failure(
                "SonarQube for IDE is not available. "
                "Please ensure SonarQube for IDE is running."
            )

        enabled = arguments.get_boolean_or_throw(self.ENABLED_PROPERTY)

        bridge_response = await self._bridge_client.request_toggle_automatic_analysis(
            enabled
        )
        if not bridge_response.is_successful():
            error_message = bridge_response.error_message()
            if error_message is None:
                error_message = "Failed to toggle automatic analysis. Check logs for details."
            return _Result.failure(error_message)

        message = f"Successfully toggled automatic analysis to {enabled}."
        response = ToggleAutomaticAnalysisToolResponse(
            success=True,
            enabled=enabled,
            message=message,
        )
        return _Result.success(response)
