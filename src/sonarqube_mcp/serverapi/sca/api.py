# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""ScaApi — async client for the SonarQube SCA (Software Composition Analysis) REST API.

Ported from:
  serverapi/sca/ScaApi.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.helper import ServerApiHelper
from sonarqube_mcp.serverapi.sca.responses import DependencyRisksResponse, FeatureEnabledResponse
from sonarqube_mcp.serverapi.url_builder import UrlBuilder


class ScaApi:
    """Async client for SCA endpoints."""

    DEPENDENCY_RISKS_PATH = "/sca/issues-releases"
    FEATURE_ENABLED_PATH = "/sca/feature-enabled"

    def __init__(self, helper: ServerApiHelper) -> None:
        self._helper = helper

    async def is_sca_enabled(self) -> bool:
        """Return True if SCA is enabled for the configured organization."""
        organization = self._helper.organization
        if not organization or not organization.strip():
            return False
        path = (
            UrlBuilder(self.FEATURE_ENABLED_PATH)
            .add_param("organization", organization)
            .build()
        )
        try:
            response = await self._helper.get_api_subdomain(path)
            return FeatureEnabledResponse.model_validate_json(response.body_as_string()).enabled
        except Exception:  # noqa: BLE001
            return False

    async def get_dependency_risks(
        self,
        project_key: str,
        branch_key: str | None = None,
        pull_request_key: str | None = None,
        page_index: int | None = None,
        page_size: int | None = None,
    ) -> DependencyRisksResponse:
        """Fetch dependency risk issues for the given project."""
        path = self._build_path(project_key, branch_key, pull_request_key, page_index, page_size)
        if self._helper.is_sonarqube_cloud():
            response = await self._helper.get_api_subdomain(path)
        else:
            response = await self._helper.get("/api/v2" + path)
        return DependencyRisksResponse.model_validate_json(response.body_as_string())

    @staticmethod
    def _build_path(
        project_key: str,
        branch_key: str | None,
        pull_request_key: str | None,
        page_index: int | None,
        page_size: int | None,
    ) -> str:
        return (
            UrlBuilder(ScaApi.DEPENDENCY_RISKS_PATH)
            .add_param("projectKey", project_key)
            .add_param("branchKey", branch_key)
            .add_param("pullRequestKey", pull_request_key)
            .add_param("pageIndex", page_index)
            .add_param("pageSize", page_size)
            .build()
        )
