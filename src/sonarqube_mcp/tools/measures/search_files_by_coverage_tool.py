# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""SearchFilesByCoverageTool.

Ported from:
  tools/measures/SearchFilesByCoverageTool.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.measures.api import ComponentTreeParams
from sonarqube_mcp.serverapi.measures.responses import (
    ComponentMeasuresResponse,
    ComponentTreeResponse,
)
from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.branch_pr_context import BranchPullRequestContext
from sonarqube_mcp.tools.measures.responses import (
    SearchFilesByCoverageToolResponse,
    SearchFilesByCoverageToolResponseFileWithCoverage,
    SearchFilesByCoverageToolResponseProjectSummary,
)
from sonarqube_mcp.tools.parameters import PAGE_INDEX, PAGE_SIZE, PROJECT_KEY
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder

_METRIC_COVERAGE = "coverage"
_METRIC_LINES_TO_COVER = "lines_to_cover"
_METRIC_UNCOVERED_LINES = "uncovered_lines"


class SearchFilesByCoverageTool(Tool):
    """Search for files in a project sorted by coverage (ascending)."""

    TOOL_NAME: str = "search_files_by_coverage"
    PROJECT_KEY_PROPERTY: str = PROJECT_KEY
    BRANCH_PROPERTY: str = BranchPullRequestContext.BRANCH_PROPERTY
    PULL_REQUEST_PROPERTY: str = BranchPullRequestContext.PULL_REQUEST_PROPERTY
    MAX_COVERAGE_PROPERTY: str = "maxCoverage"
    PAGE_INDEX_PROPERTY: str = PAGE_INDEX
    PAGE_SIZE_PROPERTY: str = PAGE_SIZE

    def __init__(
        self,
        server_api_provider: ServerApiProvider,
        configured_project_key: str | None = None,
    ) -> None:
        definition = (
            SchemaToolBuilder.for_output(SearchFilesByCoverageToolResponse)
            .set_name(self.TOOL_NAME)
            .set_title("Search SonarQube Files by Coverage")
            .set_description(
                "Search for files in a project sorted by coverage (ascending - worst coverage first). "
                "This tool helps identify files that need test coverage improvements."
            )
            .add_project_key_property(self.PROJECT_KEY_PROPERTY, configured_project_key)
            .add_branch_and_pull_request_properties()
            .add_number_property(
                self.MAX_COVERAGE_PROPERTY,
                "Only return files with coverage below this threshold (0-100)",
            )
            .add_number_property(self.PAGE_INDEX_PROPERTY, "Page index (1-based, default: 1)")
            .add_number_property(
                self.PAGE_SIZE_PROPERTY, "Page size (default: 100, max: 500)"
            )
            .set_read_only_hint()
            .build()
        )
        super().__init__(definition, ToolCategory.COVERAGE)
        self._server_api_provider = server_api_provider
        self._configured_project_key = configured_project_key

    async def execute(self, arguments: _Arguments) -> _Result:
        project_key = arguments.get_project_key_with_fallback(
            self.PROJECT_KEY_PROPERTY, self._configured_project_key
        )
        branch_pull_request = BranchPullRequestContext.from_arguments(arguments)
        max_coverage = arguments.get_optional_integer(self.MAX_COVERAGE_PROPERTY)
        page_index = arguments.get_optional_integer(self.PAGE_INDEX_PROPERTY)
        page_size = arguments.get_optional_integer(self.PAGE_SIZE_PROPERTY)

        validation_error = branch_pull_request.validation_error()
        if validation_error is not None:
            return validation_error

        if max_coverage is not None and (max_coverage < 0 or max_coverage > 100):
            return _Result.failure("maxCoverage must be between 0 and 100")

        actual_page_index = page_index if (page_index is not None and page_index > 0) else 1
        actual_page_size = (
            min(page_size, 500) if (page_size is not None and page_size > 0) else 100
        )

        server_api = await self._server_api_provider.get()

        # First, get project-level metrics for summary
        project_metrics = await server_api.measures_api().get_component_measures(
            component=project_key,
            branch=branch_pull_request.branch,
            metric_keys=[_METRIC_COVERAGE, _METRIC_LINES_TO_COVER, _METRIC_UNCOVERED_LINES],
            pull_request=branch_pull_request.pull_request,
        )

        # Then get the file tree with coverage metrics
        metric_keys = [
            _METRIC_COVERAGE,
            "line_coverage",
            "branch_coverage",
            _METRIC_LINES_TO_COVER,
            _METRIC_UNCOVERED_LINES,
            "conditions_to_cover",
            "uncovered_conditions",
        ]

        params = ComponentTreeParams(
            component=project_key,
            branch=branch_pull_request.branch,
            metric_keys=metric_keys,
            pull_request=branch_pull_request.pull_request,
            qualifiers="FIL",
            strategy="all",
            sort="metric",
            metric_sort=_METRIC_COVERAGE,
            asc=True,
            page_index=actual_page_index,
            page_size=actual_page_size,
            additional_fields=None,
        )
        tree_response = await server_api.measures_api().get_component_tree(params)

        tool_response = _build_structured_content(
            project_key,
            tree_response,
            project_metrics,
            max_coverage,
            actual_page_index,
            actual_page_size,
        )
        return _Result.success(tool_response)


def _build_structured_content(
    project_key: str,
    tree_response: ComponentTreeResponse,
    project_metrics: ComponentMeasuresResponse,
    max_coverage: int | None,
    page_index: int,
    page_size: int,
) -> SearchFilesByCoverageToolResponse:
    # Build project summary from project metrics
    project_summary: SearchFilesByCoverageToolResponseProjectSummary | None = None
    if (
        project_metrics.component is not None
        and project_metrics.component.measures is not None
    ):
        measures_map = {m.metric: m.value for m in project_metrics.component.measures}
        project_summary = SearchFilesByCoverageToolResponseProjectSummary(
            coverage=_parse_double(measures_map.get(_METRIC_COVERAGE)),
            linesToCover=_parse_integer(measures_map.get(_METRIC_LINES_TO_COVER)),
            uncoveredLines=_parse_integer(measures_map.get(_METRIC_UNCOVERED_LINES)),
        )

    # Build file list with coverage info, applying filters
    files: list[SearchFilesByCoverageToolResponseFileWithCoverage] = []
    for comp in tree_response.components:
        measures_map2 = (
            {m.metric: m.value for m in comp.measures}
            if comp.measures is not None
            else {}
        )
        coverage = _parse_double(measures_map2.get(_METRIC_COVERAGE))
        line_coverage = _parse_double(measures_map2.get("line_coverage"))
        branch_coverage = _parse_double(measures_map2.get("branch_coverage"))
        lines_to_cover = _parse_integer(measures_map2.get(_METRIC_LINES_TO_COVER))
        uncovered_lines = _parse_integer(measures_map2.get(_METRIC_UNCOVERED_LINES))
        conditions_to_cover = _parse_integer(measures_map2.get("conditions_to_cover"))
        uncovered_conditions = _parse_integer(measures_map2.get("uncovered_conditions"))

        if coverage is None:
            continue
        if max_coverage is not None and coverage > max_coverage:
            continue

        files.append(
            SearchFilesByCoverageToolResponseFileWithCoverage(
                key=comp.key,
                path=comp.path if comp.path is not None else comp.name,
                coverage=coverage,
                lineCoverage=line_coverage,
                branchCoverage=branch_coverage,
                linesToCover=lines_to_cover,
                uncoveredLines=uncovered_lines,
                conditionsToCover=conditions_to_cover,
                uncoveredConditions=uncovered_conditions,
            )
        )

    return SearchFilesByCoverageToolResponse(
        projectKey=project_key,
        totalFiles=tree_response.paging.total,
        filesReturned=len(files),
        pageIndex=page_index,
        pageSize=page_size,
        projectSummary=project_summary,
        files=files,
    )


def _parse_double(value: str | None) -> float | None:
    if value is None or not value:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def _parse_integer(value: str | None) -> int | None:
    if value is None or not value:
        return None
    try:
        return int(value)
    except ValueError:
        return None
