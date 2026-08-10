# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""ProjectStatusTool.

Ported from:
  tools/qualitygates/ProjectStatusTool.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.serverapi.quality_gates.responses import ProjectStatusResponse
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.branch_pr_context import BranchPullRequestContext
from sonarqube_mcp.tools.parameters import PROJECT_KEY
from sonarqube_mcp.tools.quality_gates.responses import (
    ProjectStatusToolResponse,
    ProjectStatusToolResponseCondition,
)
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder


class ProjectStatusTool(Tool):
    """Get the Quality Gate Status for a project."""

    TOOL_NAME: str = "get_project_quality_gate_status"
    ANALYSIS_ID_PROPERTY: str = "analysisId"
    BRANCH_PROPERTY: str = BranchPullRequestContext.BRANCH_PROPERTY
    PROJECT_ID_PROPERTY: str = "projectId"
    PROJECT_KEY_PROPERTY: str = PROJECT_KEY
    PULL_REQUEST_PROPERTY: str = BranchPullRequestContext.PULL_REQUEST_PROPERTY

    def __init__(self, server_api_provider: ServerApiProvider) -> None:
        definition = (
            SchemaToolBuilder.for_output(ProjectStatusToolResponse)
            .set_name(self.TOOL_NAME)
            .set_title("Get SonarQube Project Quality Gate Status")
            .set_description(
                f"Get the Quality Gate Status for a project. Either '{self.ANALYSIS_ID_PROPERTY}', "
                f"'{self.PROJECT_ID_PROPERTY}' or '{self.PROJECT_KEY_PROPERTY}' must be provided.\n"
            )
            .add_string_property(
                self.ANALYSIS_ID_PROPERTY,
                "The optional analysis ID to get the status for, for example 'AU-TpxcA-iU5OvuD2FL1'",
            )
            .add_branch_and_pull_request_properties()
            .add_string_property(
                self.PROJECT_ID_PROPERTY,
                "The optional project ID to get the status for, for example 'AU-Tpxb--iU5OvuD2FLy'. "
                "Doesn't work with branches or pull requests.\n",
            )
            .add_string_property(
                self.PROJECT_KEY_PROPERTY,
                "The optional project key to get the status for, for example 'my_project'",
            )
            .set_read_only_hint()
            .build()
        )
        super().__init__(definition, ToolCategory.QUALITY_GATES)
        self._server_api_provider = server_api_provider

    async def execute(self, arguments: _Arguments) -> _Result:
        analysis_id = arguments.get_optional_string(self.ANALYSIS_ID_PROPERTY)
        branch_pull_request = BranchPullRequestContext.from_arguments(arguments)
        project_id = arguments.get_optional_string(self.PROJECT_ID_PROPERTY)
        project_key = arguments.get_optional_string(self.PROJECT_KEY_PROPERTY)

        if analysis_id is None and project_id is None and project_key is None:
            return _Result.failure(
                f"Either '{self.ANALYSIS_ID_PROPERTY}', '{self.PROJECT_ID_PROPERTY}' "
                f"or '{self.PROJECT_KEY_PROPERTY}' must be provided"
            )

        validation_error = branch_pull_request.validation_error()
        if validation_error is not None:
            return validation_error

        if project_id is not None and (
            branch_pull_request.branch is not None or branch_pull_request.pull_request is not None
        ):
            return _Result.failure("Project ID doesn't work with branches or pull requests")

        server_api = await self._server_api_provider.get()
        project_status = await server_api.quality_gates_api().get_project_quality_gate_status(
            analysis_id=analysis_id,
            branch=branch_pull_request.branch,
            project_id=project_id,
            project_key=project_key,
            pull_request=branch_pull_request.pull_request,
        )
        tool_response = _build_structured_content(project_status)
        return _Result.success(tool_response)


def _build_structured_content(project_status: ProjectStatusResponse) -> ProjectStatusToolResponse:
    status = project_status.project_status
    conditions = [
        ProjectStatusToolResponseCondition(
            metricKey=c.metric_key,
            status=c.status,
            errorThreshold=c.error_threshold,
            actualValue=c.actual_value,
        )
        for c in status.conditions
    ]
    return ProjectStatusToolResponse(
        status=status.status,
        conditions=conditions,
        ignoredConditions=None,
    )
