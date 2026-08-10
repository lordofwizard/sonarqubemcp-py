# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""SearchSecurityHotspotsTool.

Ported from:
  tools/hotspots/SearchSecurityHotspotsTool.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.hotspots.api import SearchParams
from sonarqube_mcp.serverapi.hotspots.responses import SearchResponse
from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.branch_pr_context import BranchPullRequestContext, Params
from sonarqube_mcp.tools.hotspots.responses import (
    Hotspot,
    SearchPaging,
    SearchSecurityHotspotsToolResponse,
    SearchTextRange,
)
from sonarqube_mcp.tools.parameters import PAGE_INDEX, PAGE_SIZE
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder

_VALID_STATUSES = ["TO_REVIEW", "REVIEWED"]
_VALID_RESOLUTIONS = ["FIXED", "SAFE", "ACKNOWLEDGED"]

PROJECT_KEY_PROPERTY = "projectKey"
HOTSPOT_KEYS_PROPERTY = "hotspotKeys"
FILES_PROPERTY = "files"
STATUS_PROPERTY = "status"
RESOLUTION_PROPERTY = "resolution"
SINCE_LEAK_PERIOD_PROPERTY = "sinceLeakPeriod"
ONLY_MINE_PROPERTY = "onlyMine"


class SearchSecurityHotspotsTool(Tool):
    """Search for Security Hotspots in a SonarQube project."""

    TOOL_NAME: str = "search_security_hotspots"

    def __init__(self, server_api_provider: ServerApiProvider) -> None:
        definition = (
            SchemaToolBuilder.for_output(SearchSecurityHotspotsToolResponse)
            .set_name(self.TOOL_NAME)
            .set_title("Search SonarQube Security Hotspots")
            .set_description("Search for Security Hotspots in a project.")
            .add_string_property(
                PROJECT_KEY_PROPERTY,
                "The key of the project or application to search in. Required unless hotspotKeys is provided.",
            )
            .add_array_property(
                HOTSPOT_KEYS_PROPERTY,
                "string",
                "Comma-separated list of specific Security Hotspot keys to retrieve. "
                "Required unless projectKey is provided.",
            )
            .add_branch_and_pull_request_properties()
            .add_array_property(FILES_PROPERTY, "string", "An optional list of file paths to filter Security Hotspots")
            .add_enum_property(STATUS_PROPERTY, _VALID_STATUSES, "Filter by review status")
            .add_enum_property(
                RESOLUTION_PROPERTY,
                _VALID_RESOLUTIONS,
                "Filter by resolution (when status is REVIEWED)",
            )
            .add_boolean_property(
                SINCE_LEAK_PERIOD_PROPERTY,
                "If true, only Security Hotspots created since the leak period (new code period) are returned",
            )
            .add_boolean_property(
                ONLY_MINE_PROPERTY,
                "If true, only Security Hotspots assigned to the current user are returned",
            )
            .add_number_property(PAGE_INDEX, "An optional 1-based page index. Defaults to 1.")
            .add_number_property(
                PAGE_SIZE,
                "An optional page size. Must be greater than 0 and less than or equal to 500. Defaults to 100.",
            )
            .set_read_only_hint()
            .build()
        )
        super().__init__(definition, ToolCategory.SECURITY_HOTSPOTS)
        self._server_api_provider = server_api_provider

    async def execute(self, arguments: _Arguments) -> _Result:
        validation_error = _validate_arguments(arguments)
        if validation_error is not None:
            return _Result.failure(validation_error)

        bp: Params = BranchPullRequestContext.from_arguments(arguments)
        branch_pr_error = bp.validation_error()
        if branch_pr_error is not None:
            return branch_pr_error

        search_params = _extract_search_params(arguments, bp)
        server_api = await self._server_api_provider.get()
        response = await server_api.hotspots_api().search(search_params)
        tool_response = _build_structured_content(response)
        return _Result.success(tool_response)


def _validate_arguments(arguments: _Arguments) -> str | None:
    project_key = arguments.get_optional_string(PROJECT_KEY_PROPERTY)
    hotspot_keys = arguments.get_optional_string_list(HOTSPOT_KEYS_PROPERTY)

    has_project_key = project_key is not None and project_key != ""
    has_hotspot_keys = hotspot_keys is not None and len(hotspot_keys) > 0

    if not has_project_key and not has_hotspot_keys:
        return "Either 'projectKey' or 'hotspotKeys' must be provided"
    return None


def _extract_search_params(arguments: _Arguments, bp: Params) -> SearchParams:
    return SearchParams.model_validate(
        {
            "projectKey": arguments.get_optional_string(PROJECT_KEY_PROPERTY),
            "branch": bp.branch,
            "pullRequest": bp.pull_request,
            "files": arguments.get_optional_string_list(FILES_PROPERTY),
            "hotspots": arguments.get_optional_string_list(HOTSPOT_KEYS_PROPERTY),
            "status": arguments.get_optional_enum_value(STATUS_PROPERTY, _VALID_STATUSES),
            "resolution": arguments.get_optional_enum_value(RESOLUTION_PROPERTY, _VALID_RESOLUTIONS),
            "sinceLeakPeriod": arguments.get_optional_boolean(SINCE_LEAK_PERIOD_PROPERTY),
            "onlyMine": arguments.get_optional_boolean(ONLY_MINE_PROPERTY),
            "page": arguments.get_optional_page_index(),
            "pageSize": arguments.get_optional_page_size(),
        }
    )


def _build_structured_content(response: SearchResponse) -> SearchSecurityHotspotsToolResponse:
    hotspots_list = response.hotspots or []
    hotspots = [
        Hotspot(
            key=h.key,
            component=h.component,
            project=h.project,
            securityCategory=h.security_category,
            vulnerabilityProbability=h.vulnerability_probability,
            status=h.status,
            resolution=h.resolution,
            line=h.line,
            message=h.message,
            assignee=h.assignee,
            author=h.author,
            creationDate=h.creation_date,
            updateDate=h.update_date,
            textRange=(
                SearchTextRange(
                    startLine=h.text_range.start_line,
                    endLine=h.text_range.end_line,
                    startOffset=h.text_range.start_offset,
                    endOffset=h.text_range.end_offset,
                )
                if h.text_range is not None
                else None
            ),
            ruleKey=h.rule_key,
        )
        for h in hotspots_list
    ]

    paging = response.paging
    if paging is None:
        paging_response = SearchPaging(pageIndex=1, pageSize=0, total=0)
    else:
        paging_response = SearchPaging(
            pageIndex=paging.page_index,
            pageSize=paging.page_size,
            total=paging.total,
        )

    return SearchSecurityHotspotsToolResponse(hotspots=hotspots, paging=paging_response)
