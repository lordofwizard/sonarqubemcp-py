# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""SourcesApi — async client for the SonarQube Sources REST API.

Ported from:
  serverapi/sources/SourcesApi.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.helper import ServerApiHelper
from sonarqube_mcp.serverapi.sources.responses import ScmResponse, SourceLinesResponse
from sonarqube_mcp.serverapi.url_builder import UrlBuilder


class SourcesApi:
    """Async client for ``/api/sources/*`` endpoints."""

    SOURCES_RAW_PATH = "/api/sources/raw"
    SOURCES_SCM_PATH = "/api/sources/scm"
    SOURCES_LINES_PATH = "/api/sources/lines"

    def __init__(self, helper: ServerApiHelper) -> None:
        self._helper = helper

    async def get_raw_source(
        self,
        key: str,
        branch: str | None = None,
        pull_request: str | None = None,
    ) -> str:
        url = (
            UrlBuilder(self.SOURCES_RAW_PATH)
            .add_param("key", key)
            .add_param("branch", branch)
            .add_param("pullRequest", pull_request)
            .build()
        )
        async with await self._helper.get(url) as response:
            return response.body_as_string()

    async def get_scm_info(
        self,
        key: str,
        commits_by_line: bool | None = None,
        from_: int | None = None,
        to: int | None = None,
    ) -> ScmResponse:
        url = (
            UrlBuilder(self.SOURCES_SCM_PATH)
            .add_param("key", key)
            .add_param("commits_by_line", commits_by_line)
            .add_param("from", from_)
            .add_param("to", to)
            .build()
        )
        async with await self._helper.get(url) as response:
            return ScmResponse.model_validate_json(response.body_as_string())

    async def get_source_lines(
        self,
        key: str,
        branch: str | None = None,
        pull_request: str | None = None,
        from_: int | None = None,
        to: int | None = None,
    ) -> SourceLinesResponse:
        url = (
            UrlBuilder(self.SOURCES_LINES_PATH)
            .add_param("key", key)
            .add_param("branch", branch)
            .add_param("pullRequest", pull_request)
            .add_param("from", from_)
            .add_param("to", to)
            .build()
        )
        async with await self._helper.get(url) as response:
            return SourceLinesResponse.model_validate_json(response.body_as_string())
