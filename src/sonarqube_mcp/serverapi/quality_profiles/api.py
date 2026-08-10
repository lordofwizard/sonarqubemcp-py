# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""QualityProfilesApi — async client for the SonarQube Quality Profiles REST API.

Ported from:
  serverapi/qualityprofiles/QualityProfilesApi.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.helper import ServerApiHelper
from sonarqube_mcp.serverapi.quality_profiles.responses import SearchResponse
from sonarqube_mcp.serverapi.url_builder import UrlBuilder


class QualityProfilesApi:
    """Async client for ``/api/qualityprofiles/*`` endpoints."""

    SEARCH_PATH = "/api/qualityprofiles/search"

    def __init__(self, helper: ServerApiHelper) -> None:
        self._helper = helper

    async def get_quality_profiles(self, project_key: str | None = None) -> SearchResponse:
        url = UrlBuilder(self.SEARCH_PATH)
        url.add_param("organization", self._helper.organization)
        if project_key is not None:
            url.add_param("project", project_key)
        else:
            url.add_param("defaults", "true")
        async with await self._helper.get(url.build()) as response:
            return SearchResponse.model_validate_json(response.body_as_string())
