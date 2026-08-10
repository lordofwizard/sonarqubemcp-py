# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""ComponentsApi — async REST client for /api/components/*.

Ported from:
  serverapi/components/ComponentsApi.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.components.responses import SearchResponse
from sonarqube_mcp.serverapi.helper import ServerApiHelper
from sonarqube_mcp.serverapi.url_builder import UrlBuilder


class ComponentsApi:
    COMPONENTS_SEARCH_PATH = "/api/components/search"

    def __init__(self, helper: ServerApiHelper) -> None:
        self._helper = helper

    async def search_projects(
        self,
        page: int,
        page_size: int | None = None,
        search_query: str | None = None,
    ) -> SearchResponse:
        builder = (
            UrlBuilder(self.COMPONENTS_SEARCH_PATH)
            .add_param("p", page)
            .add_param("ps", page_size)
            .add_param("q", search_query)
        )

        organization = self._helper.organization
        if organization is not None:
            builder.add_param("organization", organization)
        else:
            builder.add_param("qualifiers", "TRK")

        response = await self._helper.get(builder.build())
        return SearchResponse.model_validate_json(response.body_as_string())
