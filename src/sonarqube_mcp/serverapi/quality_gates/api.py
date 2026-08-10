# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""QualityGatesApi — async client for the SonarQube Quality Gates REST API.

Ported from:
  serverapi/qualitygates/QualityGatesApi.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.helper import ServerApiHelper
from sonarqube_mcp.serverapi.quality_gates.responses import ListResponse, ProjectStatusResponse
from sonarqube_mcp.serverapi.url_builder import UrlBuilder


class QualityGatesApi:
    """Async client for ``/api/qualitygates/*`` endpoints."""

    PROJECT_STATUS_PATH = "/api/qualitygates/project_status"
    LIST_PATH = "/api/qualitygates/list"

    def __init__(self, helper: ServerApiHelper) -> None:
        self._helper = helper

    async def get_project_quality_gate_status(
        self,
        analysis_id: str | None = None,
        branch: str | None = None,
        project_id: str | None = None,
        project_key: str | None = None,
        pull_request: str | None = None,
    ) -> ProjectStatusResponse:
        path = self._build_status_path(analysis_id, branch, project_id, project_key, pull_request)
        async with await self._helper.get(path) as response:
            return ProjectStatusResponse.model_validate_json(response.body_as_string())

    async def list(self) -> ListResponse:
        path = self._build_list_path(self._helper.organization)
        async with await self._helper.get(path) as response:
            return ListResponse.model_validate_json(response.body_as_string())

    @staticmethod
    def _build_status_path(
        analysis_id: str | None,
        branch: str | None,
        project_id: str | None,
        project_key: str | None,
        pull_request: str | None,
    ) -> str:
        return (
            UrlBuilder(QualityGatesApi.PROJECT_STATUS_PATH)
            .add_param("analysisId", analysis_id)
            .add_param("branch", branch)
            .add_param("projectId", project_id)
            .add_param("projectKey", project_key)
            .add_param("pullRequest", pull_request)
            .build()
        )

    @staticmethod
    def _build_list_path(organization: str | None) -> str:
        return (
            UrlBuilder(QualityGatesApi.LIST_PATH)
            .add_param("organization", organization)
            .build()
        )
