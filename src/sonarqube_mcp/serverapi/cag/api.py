# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""CagApi — async client for the SonarQube CAG (Content Aware Gating) REST API.

Ported from:
  serverapi/cag/CagApi.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from sonarqube_mcp.logging import McpLogger
from sonarqube_mcp.serverapi.helper import ServerApiHelper

_LOG = McpLogger.get_instance()


class CagEntitlementResponse(BaseModel):
    """Response DTO for the CAG entitlement endpoint."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    has_entitlement: bool


class CagApi:
    """Async client for CAG endpoints."""

    CAG_ENTITLEMENT_PATH = "/cag/cag-entitlement/"

    def __init__(self, helper: ServerApiHelper) -> None:
        self._helper = helper

    async def get_cag_entitlement(self, organization_uuid_v4: str) -> CagEntitlementResponse | None:
        """Return CAG entitlement for the given organization UUID, or None on error."""
        try:
            response = await self._helper.get_api_subdomain(
                self.CAG_ENTITLEMENT_PATH + organization_uuid_v4
            )
            return CagEntitlementResponse.model_validate_json(response.body_as_string())
        except Exception as exc:  # noqa: BLE001
            _LOG.warn(
                f"Could not retrieve CAG entitlement for organization '{organization_uuid_v4}': {exc}"
            )
            return None
