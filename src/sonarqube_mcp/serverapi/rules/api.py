# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""RulesApi — async client for the SonarQube Rules REST API.

Ported from:
  serverapi/rules/RulesApi.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.helper import ServerApiHelper
from sonarqube_mcp.serverapi.rules.responses import SearchResponse, ShowResponse
from sonarqube_mcp.serverapi.url_builder import UrlBuilder


class RulesApi:
    """Async client for ``/api/rules/*`` endpoints.

    Ported from ``RulesApi.java``.
    """

    SHOW_PATH = "/api/rules/show"
    SEARCH_PATH = "/api/rules/search"

    def __init__(self, helper: ServerApiHelper) -> None:
        self._helper = helper

    async def show_rule(self, rule_key: str) -> ShowResponse:
        path = self._build_show_path(rule_key)
        async with await self._helper.get(path) as response:
            return ShowResponse.model_validate_json(response.body_as_string())

    async def search(self, quality_profile_key: str, page: int) -> SearchResponse:
        url = (
            UrlBuilder(self.SEARCH_PATH)
            .add_param("qprofile", quality_profile_key)
            .add_param("organization", self._helper.organization)
            .add_param("activation", "true")
            .add_param("f", "templateKey,actives")
            .add_param("p", page)
            .build()
        )
        async with await self._helper.get(url) as response:
            return SearchResponse.model_validate_json(response.body_as_string())

    def _build_show_path(self, rule_key: str) -> str:
        return (
            UrlBuilder(self.SHOW_PATH)
            .add_param("key", rule_key)
            .add_param("organization", self._helper.organization)
            .build()
        )
