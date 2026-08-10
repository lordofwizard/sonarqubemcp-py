# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""GetFileCoverageDetailsTool.

Ported from:
  tools/sources/GetFileCoverageDetailsTool.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.serverapi.sources.responses import SourceLinesResponse
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.branch_pr_context import BranchPullRequestContext
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder
from sonarqube_mcp.tools.sources.responses import (
    GetFileCoverageDetailsToolResponse,
    GetFileCoverageDetailsToolResponseCoverageSummary,
    GetFileCoverageDetailsToolResponsePartiallyConditionalLine,
    GetFileCoverageDetailsToolResponseUncoveredLine,
)


class GetFileCoverageDetailsTool(Tool):
    """Get complete line-by-line coverage information for a file."""

    TOOL_NAME: str = "get_file_coverage_details"
    KEY_PROPERTY: str = "key"
    BRANCH_PROPERTY: str = BranchPullRequestContext.BRANCH_PROPERTY
    PULL_REQUEST_PROPERTY: str = BranchPullRequestContext.PULL_REQUEST_PROPERTY

    def __init__(self, server_api_provider: ServerApiProvider) -> None:
        definition = (
            SchemaToolBuilder.for_output(GetFileCoverageDetailsToolResponse)
            .set_name(self.TOOL_NAME)
            .set_title("Get SonarQube File Coverage Details")
            .set_description(
                "Get complete line-by-line coverage information for a file, "
                "including which exact lines are uncovered and which have partially covered branches. "
                "This tool helps identify precisely where to add test coverage. "
                "Use after identifying files with low coverage via search_files_by_coverage."
            )
            .add_required_string_property(
                self.KEY_PROPERTY, "File key (e.g. my_project:src/foo/Bar.java)"
            )
            .add_branch_and_pull_request_properties()
            .set_read_only_hint()
            .build()
        )
        super().__init__(definition, ToolCategory.COVERAGE)
        self._server_api_provider = server_api_provider

    async def execute(self, arguments: _Arguments) -> _Result:
        key = arguments.get_string_or_throw(self.KEY_PROPERTY)
        branch_pull_request = BranchPullRequestContext.from_arguments(arguments)
        validation_error = branch_pull_request.validation_error()
        if validation_error is not None:
            return validation_error

        try:
            server_api = await self._server_api_provider.get()
            source_lines_response = await server_api.sources_api().get_source_lines(
                key=key,
                branch=branch_pull_request.branch,
                pull_request=branch_pull_request.pull_request,
                from_=None,
                to=None,
            )

            # Extract file path from key (after the colon)
            file_path: str | None = None
            if ":" in key:
                file_path = key[key.index(":") + 1 :]

            tool_response = _build_coverage_response(key, file_path, source_lines_response)
            return _Result.success(tool_response)
        except Exception as e:  # noqa: BLE001
            return _Result.failure(f"Failed to retrieve coverage details: {e}")


def _build_coverage_response(
    key: str,
    file_path: str | None,
    response: SourceLinesResponse,
) -> GetFileCoverageDetailsToolResponse:
    sources = response.sources

    total_lines = len(sources)
    coverable_lines = [line for line in sources if line.is_coverable()]
    covered_lines_count = sum(1 for line in coverable_lines if not line.is_uncovered())
    uncovered_lines_count = len(coverable_lines) - covered_lines_count

    line_coverage_percent = (
        100.0
        if not coverable_lines
        else covered_lines_count * 100.0 / len(coverable_lines)
    )

    total_conditions = sum(
        (line.conditions if line.conditions is not None else 0) for line in sources
    )
    covered_conditions = sum(
        (line.covered_conditions if line.covered_conditions is not None else 0)
        for line in sources
    )
    uncovered_conditions = total_conditions - covered_conditions

    branch_coverage_percent = (
        100.0
        if total_conditions == 0
        else covered_conditions * 100.0 / total_conditions
    )

    summary = GetFileCoverageDetailsToolResponseCoverageSummary(
        totalLines=total_lines,
        coverableLines=len(coverable_lines),
        coveredLines=covered_lines_count,
        uncoveredLines=uncovered_lines_count,
        lineCoveragePercent=line_coverage_percent,
        totalConditions=total_conditions,
        coveredConditions=covered_conditions,
        uncoveredConditions=uncovered_conditions,
        branchCoveragePercent=branch_coverage_percent,
    )

    uncovered_line_list = [
        GetFileCoverageDetailsToolResponseUncoveredLine(lineNumber=line.line)
        for line in sources
        if line.is_uncovered()
    ]

    partially_conditional_lines = [
        GetFileCoverageDetailsToolResponsePartiallyConditionalLine(
            lineNumber=line.line,
            totalConditions=line.conditions if line.conditions is not None else 0,
            coveredConditions=line.covered_conditions if line.covered_conditions is not None else 0,
            uncoveredConditions=(
                (line.conditions if line.conditions is not None else 0)
                - (line.covered_conditions if line.covered_conditions is not None else 0)
            ),
        )
        for line in sources
        if line.has_partial_branch_coverage() or line.has_no_branch_coverage()
    ]

    return GetFileCoverageDetailsToolResponse(
        fileKey=key,
        filePath=file_path,
        summary=summary,
        uncoveredLines=uncovered_line_list,
        partiallyConditionalLines=partially_conditional_lines,
    )
