# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""SearchMyProjectsTool.

Ported from:
  tools/projects/SearchMyProjectsTool.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.components.responses import SearchResponse
from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.parameters import PAGE_INDEX, PAGE_SIZE
from sonarqube_mcp.tools.projects.responses import (
    Paging,
    Project,
    SearchMyProjectsToolResponse,
)
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder

MAX_PAGE_SIZE = 500
SEARCH_QUERY_PROPERTY = "q"


class SearchMyProjectsTool(Tool):
    """Find SonarQube projects in your instance or organization."""

    TOOL_NAME: str = "search_my_sonarqube_projects"

    def __init__(self, server_api_provider: ServerApiProvider, is_sonarqube_cloud: bool) -> None:
        scope = "organization" if is_sonarqube_cloud else "instance"
        description = (
            "Find SonarQube projects in your " + scope + ". "
            "Supports searching by project name or key. "
            "Use this first when projectKey is unknown - most other tools require the project key from this response."
        )
        definition = (
            SchemaToolBuilder.for_output(SearchMyProjectsToolResponse)
            .set_name(self.TOOL_NAME)
            .set_title("Search My SonarQube Projects")
            .set_description(description)
            .add_number_property(PAGE_INDEX, "An optional 1-based page index. Defaults to 1.")
            .add_number_property(
                PAGE_SIZE,
                "An optional page size. Must be greater than 0 and less than or equal to 500. Defaults to 500.",
            )
            .add_string_property(
                SEARCH_QUERY_PROPERTY,
                "An optional search query to filter projects by name (partial match) or key (exact match).",
            )
            .set_read_only_hint()
            .build()
        )
        super().__init__(definition, ToolCategory.PROJECTS)
        self._server_api_provider = server_api_provider

    async def execute(self, arguments: _Arguments) -> _Result:
        page = arguments.get_page_index_or_default(1)
        page_size = arguments.get_page_size_or_default(MAX_PAGE_SIZE)
        search_query = arguments.get_optional_string(SEARCH_QUERY_PROPERTY)

        if page_size <= 0 or page_size > MAX_PAGE_SIZE:
            return _Result.failure(
                f"Page size must be greater than 0 and less than or equal to {MAX_PAGE_SIZE}"
            )

        server_api = await self._server_api_provider.get()
        projects = await server_api.components_api().search_projects(page, page_size, search_query)
        tool_response = _build_structured_content(projects)
        return _Result.success(tool_response)


def _build_structured_content(response: SearchResponse) -> SearchMyProjectsToolResponse:
    components = response.components or []
    projects = [Project(key=p.key, name=p.name) for p in components]

    paging = response.paging
    if paging is None:
        paging_response = Paging(pageIndex=1, pageSize=0, total=0, hasNextPage=False)
    else:
        page_index = paging.page_index or 1
        page_size = paging.page_size or 0
        total = paging.total or 0
        has_next_page = (page_index * page_size) < total
        paging_response = Paging(
            pageIndex=page_index,
            pageSize=page_size,
            total=total,
            hasNextPage=has_next_page,
        )

    return SearchMyProjectsToolResponse(projects=projects, paging=paging_response)
