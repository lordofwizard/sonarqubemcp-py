# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""A3sAnalysisApi — async client for the SonarQube A3S Analysis REST API.

Ported from:
  serverapi/a3s/A3sAnalysisApi.java
"""
from __future__ import annotations

from sonarqube_mcp.logging import McpLogger
from sonarqube_mcp.serverapi.a3s.requests import AnalysisCreationRequest
from sonarqube_mcp.serverapi.a3s.responses import AnalysisResponse, OrgConfigResponse
from sonarqube_mcp.serverapi.helper import ServerApiHelper

_LOG = McpLogger.get_instance()

_JSON_CONTENT_TYPE = "application/json"


class A3sAnalysisApi:
    """Async client for A3S analysis endpoints."""

    ANALYSES_PATH = "/a3s-analysis/analyses"
    A3S_ORG_CONFIG_PATH = "/a3s-analysis/org-config/"

    def __init__(self, helper: ServerApiHelper) -> None:
        self._helper = helper

    async def analyze(self, request: AnalysisCreationRequest) -> AnalysisResponse:
        """Submit a code analysis request and return the result."""
        request_body = request.model_dump_json(by_alias=True, exclude_none=True)
        response = await self._helper.post_api_subdomain(
            self.ANALYSES_PATH, _JSON_CONTENT_TYPE, request_body
        )
        return AnalysisResponse.model_validate_json(response.body_as_string())

    async def get_a3s_org_config(self, organization_uuid_v4: str) -> OrgConfigResponse | None:
        """Fetch A3S org configuration for the given organization UUID, or None on error."""
        try:
            response = await self._helper.get_api_subdomain(
                self.A3S_ORG_CONFIG_PATH + organization_uuid_v4
            )
            return OrgConfigResponse.model_validate_json(response.body_as_string())
        except Exception as exc:  # noqa: BLE001
            _LOG.warn(
                f"Could not retrieve A3S org config for organization '{organization_uuid_v4}': {exc}"
            )
            return None
