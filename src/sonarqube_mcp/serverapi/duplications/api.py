# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""DuplicationsApi — async client for the SonarQube Duplications REST API.

Ported from:
  serverapi/duplications/DuplicationsApi.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.duplications.responses import DuplicationsResponse
from sonarqube_mcp.serverapi.helper import ServerApiHelper
from sonarqube_mcp.serverapi.url_builder import UrlBuilder


class DuplicationsApi:
    """Async client for ``/api/duplications/*`` endpoints."""

    DUPLICATIONS_SHOW_PATH = "/api/duplications/show"

    def __init__(self, helper: ServerApiHelper) -> None:
        self._helper = helper

    async def get_duplications(
        self,
        key: str,
        branch: str | None = None,
        pull_request: str | None = None,
    ) -> DuplicationsResponse:
        url = (
            UrlBuilder(self.DUPLICATIONS_SHOW_PATH)
            .add_param("key", key)
            .add_param("branch", branch)
            .add_param("pullRequest", pull_request)
            .build()
        )
        async with await self._helper.get(url) as response:
            return DuplicationsResponse.model_validate_json(response.body_as_string())
