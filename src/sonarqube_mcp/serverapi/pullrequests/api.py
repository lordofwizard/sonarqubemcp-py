# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""PullRequestsApi — async REST client for /api/project_pull_requests/*.

Ported from:
  serverapi/pullrequests/PullRequestsApi.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.helper import ServerApiHelper
from sonarqube_mcp.serverapi.pullrequests.responses import PullRequestsListResponse
from sonarqube_mcp.serverapi.url_builder import UrlBuilder


class PullRequestsApi:
    PULL_REQUESTS_LIST_PATH = "/api/project_pull_requests/list"

    def __init__(self, helper: ServerApiHelper) -> None:
        self._helper = helper

    async def list_pull_requests(self, project_key: str) -> PullRequestsListResponse:
        url = (
            UrlBuilder(self.PULL_REQUESTS_LIST_PATH)
            .add_param("project", project_key)
            .build()
        )
        response = await self._helper.get(url)
        return PullRequestsListResponse.model_validate_json(response.body_as_string())
