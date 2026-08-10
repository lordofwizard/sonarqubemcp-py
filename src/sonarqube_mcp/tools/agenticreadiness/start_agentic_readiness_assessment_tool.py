# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""StartAgenticReadinessAssessmentTool.

Ported from:
  tools/agenticreadiness/StartAgenticReadinessAssessmentTool.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.agenticreadiness.api import AssessmentResponse
from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.tools.agenticreadiness.responses import StartAgenticReadinessAssessmentToolResponse
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.branch_pr_context import BRANCH_PROPERTY
from sonarqube_mcp.tools.parameters import PROJECT_KEY
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder


class StartAgenticReadinessAssessmentTool(Tool):
    """Start an agentic readiness assessment for a SonarQube project."""

    TOOL_NAME: str = "start_agentic_readiness_assessment"

    PROJECT_KEY_PROPERTY: str = PROJECT_KEY
    BRANCH_PROPERTY: str = BRANCH_PROPERTY

    def __init__(
        self,
        server_api_provider: ServerApiProvider,
        configured_project_key: str | None,
    ) -> None:
        definition = (
            SchemaToolBuilder.for_output(StartAgenticReadinessAssessmentToolResponse)
            .set_name(self.TOOL_NAME)
            .set_title("Start Agentic Readiness Assessment")
            .set_description(
                "Start an agentic readiness assessment for a project. Pass a branch to assess code changes you have "
                "pushed; omit it to assess the project's default branch. Returns immediately with status PENDING and "
                "an assessmentId — use get_agentic_readiness_assessment with that ID to poll for results."
            )
            .add_project_key_property(self.PROJECT_KEY_PROPERTY, configured_project_key)
            .add_string_property(
                self.BRANCH_PROPERTY,
                "Branch to assess. Omit to use the project's default branch.",
            )
            .build()
        )
        super().__init__(definition, ToolCategory.AGENTIC_READINESS)
        self._server_api_provider = server_api_provider
        self._configured_project_key = configured_project_key

    async def execute(self, arguments: _Arguments) -> _Result:
        project_key = arguments.get_project_key_with_fallback(
            self.PROJECT_KEY_PROPERTY, self._configured_project_key
        )
        branch = arguments.get_optional_string(self.BRANCH_PROPERTY)

        api = await self._server_api_provider.get()
        project_id = await api.project_branches_api().get_project_id(project_key)
        if project_id is None:
            return _Result.failure(
                f"Could not resolve project '{project_key}'. Verify the project key is correct."
            )
        assessment = await api.agentic_readiness_api().create_assessment(project_id, branch)
        return _Result.success(_build_structured_content(assessment))


def _build_structured_content(
    response: AssessmentResponse,
) -> StartAgenticReadinessAssessmentToolResponse:
    result = response.result
    return StartAgenticReadinessAssessmentToolResponse(
        assessmentId=response.id,
        status=response.status,
        branch=response.branch,
        overallLevel=result.overall_level if result is not None else None,
        createdAt=response.created_at,
    )
