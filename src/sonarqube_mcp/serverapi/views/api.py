# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""ViewsApi — async client for the SonarQube Views REST API.

Ported from:
  serverapi/views/ViewsApi.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.helper import ServerApiHelper
from sonarqube_mcp.serverapi.url_builder import UrlBuilder
from sonarqube_mcp.serverapi.views.responses import SearchResponse


class ViewsApi:
    """Async client for ``/api/views/*`` endpoints.

    Ported from ``ViewsApi.java``.
    """

    VIEWS_SEARCH_PATH = "/api/views/search"

    def __init__(self, helper: ServerApiHelper) -> None:
        self._helper = helper

    async def search(
        self,
        query: str | None = None,
        only_favorites: bool | None = None,
        page_index: int | None = None,
        page_size: int | None = None,
    ) -> SearchResponse:
        path = _build_search_path(query, only_favorites, page_index, page_size)
        async with await self._helper.get(path) as response:
            return SearchResponse.model_validate_json(response.body_as_string())


def _build_search_path(
    query: str | None,
    only_favorites: bool | None,
    page_index: int | None,
    page_size: int | None,
) -> str:
    return (
        UrlBuilder(ViewsApi.VIEWS_SEARCH_PATH)
        .add_param("q", query)
        .add_param("onlyFavorites", only_favorites)
        .add_param("p", page_index)
        .add_param("ps", page_size)
        # VW = portfolios
        .add_param("qualifiers", "VW")
        .build()
    )
