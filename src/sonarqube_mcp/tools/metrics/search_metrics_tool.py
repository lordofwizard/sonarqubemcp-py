# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""SearchMetricsTool.

Ported from:
  tools/metrics/SearchMetricsTool.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.metrics.responses import SearchMetricsResponse
from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.metrics.responses import (
    SearchMetricsToolResponse,
    SearchMetricsToolResponseMetric,
)
from sonarqube_mcp.tools.parameters import PAGE_INDEX, PAGE_SIZE
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder


class SearchMetricsTool(Tool):
    """Search for available metrics."""

    TOOL_NAME: str = "search_metrics"
    PAGE_INDEX_PROPERTY: str = PAGE_INDEX
    PAGE_SIZE_PROPERTY: str = PAGE_SIZE

    def __init__(self, server_api_provider: ServerApiProvider) -> None:
        definition = (
            SchemaToolBuilder.for_output(SearchMetricsToolResponse)
            .set_name(self.TOOL_NAME)
            .set_title("Search SonarQube Metrics")
            .set_description("Search for available metrics")
            .add_number_property(
                self.PAGE_INDEX_PROPERTY, "1-based page index (default: 1)"
            )
            .add_number_property(
                self.PAGE_SIZE_PROPERTY,
                "Page size. Must be greater than 0 and less than or equal to 500 (default: 100)",
            )
            .set_read_only_hint()
            .build()
        )
        super().__init__(definition, ToolCategory.MEASURES)
        self._server_api_provider = server_api_provider

    async def execute(self, arguments: _Arguments) -> _Result:
        page = arguments.get_optional_page_index()
        page_size = arguments.get_optional_page_size()

        server_api = await self._server_api_provider.get()
        response = await server_api.metrics_api().search_metrics(page, page_size)
        tool_response = _build_structured_content(response)
        return _Result.success(tool_response)


def _build_structured_content(response: SearchMetricsResponse) -> SearchMetricsToolResponse:
    metrics = (
        []
        if response.metrics is None
        else [
            SearchMetricsToolResponseMetric(
                id=m.id or "",
                key=m.key,
                name=m.name,
                description=m.description,
                domain=m.domain,
                type=m.type or "",
                hidden=m.hidden or False,
                custom=m.custom or False,
            )
            for m in response.metrics
        ]
    )
    return SearchMetricsToolResponse(
        metrics=metrics,
        total=response.total,
        page=response.p,
        pageSize=response.ps,
    )
