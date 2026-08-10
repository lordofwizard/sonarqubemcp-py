# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""SearchIssuesTool.

Ported from:
  tools/issues/SearchIssuesTool.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.issues.api import SearchParams
from sonarqube_mcp.serverapi.issues.responses import SearchResponse
from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.branch_pr_context import BranchPullRequestContext, Params
from sonarqube_mcp.tools.issues.responses import (
    Issue,
    Paging,
    SearchIssuesToolResponse,
    TextRange,
)
from sonarqube_mcp.tools.parameters import PAGE_INDEX, PAGE_SIZE
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder

_VALID_SEVERITIES = ["INFO", "LOW", "MEDIUM", "HIGH", "BLOCKER"]
_VALID_IMPACT_SOFTWARE_QUALITIES = ["MAINTAINABILITY", "RELIABILITY", "SECURITY"]
_VALID_ISSUE_STATUSES = ["OPEN", "CONFIRMED", "FALSE_POSITIVE", "ACCEPTED", "FIXED", "IN_SANDBOX"]

PROJECT_KEYS_PROPERTY = "projectKeys"
FILES_PROPERTY = "files"
SEVERITIES_PROPERTY = "severities"
IMPACT_SOFTWARE_QUALITIES_PROPERTY = "impactSoftwareQualities"
ISSUE_STATUSES_PROPERTY = "issueStatuses"
ISSUE_KEY_PROPERTY = "issueKey"


class SearchIssuesTool(Tool):
    """Search for issues (bugs, vulnerabilities, code smells) in SonarQube projects."""

    TOOL_NAME: str = "search_sonar_issues_in_projects"

    def __init__(self, server_api_provider: ServerApiProvider, is_sonarqube_cloud: bool) -> None:
        scope = "my organization's projects" if is_sonarqube_cloud else "my projects"
        description = (
            "Search for issues (bugs, vulnerabilities, code smells) in " + scope + ". "
            "Filter by severities=['HIGH','BLOCKER'] for critical issues, "
            "impactSoftwareQualities=['SECURITY'] for security, "
            "issueStatuses=['OPEN'] to exclude resolved."
        )
        definition = (
            SchemaToolBuilder.for_output(SearchIssuesToolResponse)
            .set_name(self.TOOL_NAME)
            .set_title("Search SonarQube Issues")
            .set_description(description)
            .add_array_property(
                PROJECT_KEYS_PROPERTY, "string", "An optional list of SonarQube project keys to look in"
            )
            .add_array_property(
                FILES_PROPERTY,
                "string",
                "An optional list of component keys (files, directories, modules) to filter issues",
            )
            .add_branch_and_pull_request_properties()
            .add_enum_array_property(
                SEVERITIES_PROPERTY, _VALID_SEVERITIES, "An optional list of severities to filter by"
            )
            .add_enum_array_property(
                IMPACT_SOFTWARE_QUALITIES_PROPERTY,
                _VALID_IMPACT_SOFTWARE_QUALITIES,
                "An optional list of software qualities to filter by",
            )
            .add_enum_array_property(
                ISSUE_STATUSES_PROPERTY,
                _VALID_ISSUE_STATUSES,
                "An optional list of issue statuses to filter by. "
                "Note: IN_SANDBOX is valid only for SonarQube Server",
            )
            .add_array_property(
                ISSUE_KEY_PROPERTY, "string", "An optional list of issue keys to fetch specific issues"
            )
            .add_number_property(PAGE_INDEX, "An optional 1-based page index. Defaults to 1.")
            .add_number_property(
                PAGE_SIZE,
                "An optional page size. Must be greater than 0 and less than or equal to 500. Defaults to 100.",
            )
            .set_read_only_hint()
            .build()
        )
        super().__init__(definition, ToolCategory.ISSUES)
        self._server_api_provider = server_api_provider

    async def execute(self, arguments: _Arguments) -> _Result:
        bp: Params = BranchPullRequestContext.from_arguments(arguments)
        validation_error = bp.validation_error()
        if validation_error is not None:
            return validation_error

        search_params = _extract_search_params(arguments, bp)
        server_api = await self._server_api_provider.get()
        response = await server_api.issues_api().search(search_params)
        tool_response = _build_structured_content(response)
        return _Result.success(tool_response)


def _extract_search_params(
    arguments: _Arguments,
    branch_pull_request: Params,
) -> SearchParams:
    return SearchParams.model_validate(
        {
            "projects": arguments.get_optional_string_list(PROJECT_KEYS_PROPERTY),
            "branch": branch_pull_request.branch,
            "files": arguments.get_optional_string_list(FILES_PROPERTY),
            "pullRequest": branch_pull_request.pull_request,
            "severities": arguments.get_optional_enum_list(SEVERITIES_PROPERTY, _VALID_SEVERITIES),
            "impactSoftwareQualities": arguments.get_optional_enum_list(
                IMPACT_SOFTWARE_QUALITIES_PROPERTY, _VALID_IMPACT_SOFTWARE_QUALITIES
            ),
            "issueStatuses": arguments.get_optional_enum_list(ISSUE_STATUSES_PROPERTY, _VALID_ISSUE_STATUSES),
            "issueKeys": arguments.get_optional_string_list(ISSUE_KEY_PROPERTY),
            "page": arguments.get_optional_page_index(),
            "pageSize": arguments.get_optional_page_size(),
        }
    )


def _build_structured_content(response: SearchResponse) -> SearchIssuesToolResponse:
    issues_list = response.issues or []
    issues = [
        Issue(
            key=issue.key,
            rule=issue.rule,
            project=issue.project,
            component=issue.component,
            severity=issue.severity,
            status=issue.status,
            message=issue.message,
            cleanCodeAttribute=issue.clean_code_attribute,
            cleanCodeAttributeCategory=issue.clean_code_attribute_category,
            author=issue.author,
            creationDate=issue.creation_date,
            textRange=(
                TextRange(
                    startLine=issue.text_range.start_line or 0,
                    endLine=issue.text_range.end_line or 0,
                )
                if issue.text_range is not None
                else None
            ),
        )
        for issue in issues_list
    ]

    paging = response.paging
    if paging is None:
        paging_response = Paging(pageIndex=1, pageSize=0, total=0)
    else:
        paging_response = Paging(
            pageIndex=paging.page_index or 1,
            pageSize=paging.page_size or 0,
            total=paging.total or 0,
        )

    return SearchIssuesToolResponse(issues=issues, paging=paging_response)
