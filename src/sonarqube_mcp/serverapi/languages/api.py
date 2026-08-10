# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""LanguagesApi — async client for the SonarQube Languages REST API.

Ported from:
  serverapi/languages/LanguagesApi.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.helper import ServerApiHelper
from sonarqube_mcp.serverapi.languages.responses import ListResponse
from sonarqube_mcp.serverapi.url_builder import UrlBuilder


class LanguagesApi:
    """Async client for ``/api/languages/*`` endpoints."""

    LIST_PATH = "/api/languages/list"

    def __init__(self, helper: ServerApiHelper) -> None:
        self._helper = helper

    async def list(self, query: str | None = None) -> ListResponse:
        path = self._build_list_path(query)
        async with await self._helper.get(path) as response:
            return ListResponse.model_validate_json(response.body_as_string())

    @staticmethod
    def _build_list_path(query: str | None) -> str:
        return (
            UrlBuilder(LanguagesApi.LIST_PATH)
            .add_param("q", query)
            .build()
        )
