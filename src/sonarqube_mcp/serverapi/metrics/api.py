# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""MetricsApi — async client for the SonarQube Metrics REST API.

Ported from:
  serverapi/metrics/MetricsApi.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.helper import ServerApiHelper
from sonarqube_mcp.serverapi.metrics.responses import SearchMetricsResponse
from sonarqube_mcp.serverapi.url_builder import UrlBuilder


class MetricsApi:
    """Async client for ``/api/metrics/*`` endpoints."""

    SEARCH_PATH = "/api/metrics/search"

    def __init__(self, helper: ServerApiHelper) -> None:
        self._helper = helper

    async def search_metrics(
        self,
        page: int | None = None,
        page_size: int | None = None,
    ) -> SearchMetricsResponse:
        path = self._build_search_path(page, page_size)
        async with await self._helper.get(path) as response:
            return SearchMetricsResponse.model_validate_json(response.body_as_string())

    @staticmethod
    def _build_search_path(page: int | None, page_size: int | None) -> str:
        return (
            UrlBuilder(MetricsApi.SEARCH_PATH)
            .add_param("p", page)
            .add_param("ps", page_size)
            .build()
        )
