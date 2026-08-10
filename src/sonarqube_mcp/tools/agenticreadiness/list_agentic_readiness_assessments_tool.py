# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""ListAgenticReadinessAssessmentsTool.

Ported from:
  tools/agenticreadiness/ListAgenticReadinessAssessmentsTool.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.agenticreadiness.api import AssessmentResponse
from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.tools.agenticreadiness.responses import (
    AssessmentSummary,
    ListAgenticReadinessAssessmentsToolResponse,
)
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.branch_pr_context import BRANCH_PROPERTY
from sonarqube_mcp.tools.parameters import PAGE_INDEX, PAGE_SIZE, PROJECT_KEY
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder


class ListAgenticReadinessAssessmentsTool(Tool):
    """List agentic readiness assessments for a SonarQube project."""

    TOOL_NAME: str = "list_agentic_readiness_assessments"

    PROJECT_KEY_PROPERTY: str = PROJECT_KEY
    BRANCH_PROPERTY: str = BRANCH_PROPERTY
    PAGE_INDEX_PROPERTY: str = PAGE_INDEX
    PAGE_SIZE_PROPERTY: str = PAGE_SIZE

    MAX_PAGE_SIZE: int = 100

    def __init__(
        self,
        server_api_provider: ServerApiProvider,
        configured_project_key: str | None,
    ) -> None:
        definition = (
            SchemaToolBuilder.for_output(ListAgenticReadinessAssessmentsToolResponse)
            .set_name(self.TOOL_NAME)
            .set_title("List Agentic Readiness Assessments")
            .set_description(
                "List all agentic readiness assessments for a project. "
                "Returns summaries ordered newest first; use get_agentic_readiness_assessment with an assessmentId "
                "from this list to retrieve full pillar-level results. "
                "pageIndex defaults to 1, pageSize defaults to 50 (max 100) when omitted."
            )
            .add_project_key_property(self.PROJECT_KEY_PROPERTY, configured_project_key)
            .add_string_property(
                self.BRANCH_PROPERTY,
                "Filter assessments by branch name. Omit to list assessments for all branches.",
            )
            .add_number_property(self.PAGE_INDEX_PROPERTY, "1-based page index (default: 1).")
            .add_number_property(
                self.PAGE_SIZE_PROPERTY, "Number of items per page, max 100 (default: 50)."
            )
            .set_read_only_hint()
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
        page_index = arguments.get_optional_integer(self.PAGE_INDEX_PROPERTY)
        page_size = arguments.get_optional_integer(self.PAGE_SIZE_PROPERTY)

        if page_size is not None and (page_size < 1 or page_size > self.MAX_PAGE_SIZE):
            return _Result.failure(f"pageSize must be between 1 and {self.MAX_PAGE_SIZE}")
        if page_index is not None and page_index < 1:
            return _Result.failure("pageIndex must be greater than or equal to 1")

        api = await self._server_api_provider.get()
        project_id = await api.project_branches_api().get_project_id(project_key)
        if project_id is None:
            return _Result.failure(
                f"Could not resolve project '{project_key}'. Verify the project key is correct."
            )
        assessments = await api.agentic_readiness_api().list_assessments(
            project_id, branch, page_index, page_size
        )
        return _Result.success(_build_structured_content(assessments))


def _build_structured_content(
    assessments: list[AssessmentResponse],
) -> ListAgenticReadinessAssessmentsToolResponse:
    summaries = [
        AssessmentSummary(
            assessmentId=assessment.id,
            status=assessment.status,
            branch=assessment.branch,
            overallLevel=assessment.result.overall_level if assessment.result is not None else None,
            createdAt=assessment.created_at,
        )
        for assessment in assessments
    ]
    return ListAgenticReadinessAssessmentsToolResponse(assessments=summaries)
