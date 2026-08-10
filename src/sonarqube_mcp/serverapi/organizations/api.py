# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""OrganizationsApi — async REST client for organizations (SonarQube Cloud only).

Ported from:
  serverapi/organizations/OrganizationsApi.java
"""
from __future__ import annotations

import json

from sonarqube_mcp.logging import McpLogger
from sonarqube_mcp.serverapi.helper import ServerApiHelper
from sonarqube_mcp.serverapi.organizations.responses import Organization
from sonarqube_mcp.serverapi.url_builder import UrlBuilder

_LOG = McpLogger.get_instance()


class OrganizationsApi:
    ORGANIZATIONS_PATH = "/organizations/organizations"

    def __init__(self, helper: ServerApiHelper) -> None:
        self._helper = helper

    async def get_organization_uuid_v4(self, organization_key: str) -> str | None:
        """Return the UUID v4 of the organization identified by the given key.

        Only available on SonarQube Cloud.  Returns ``None`` on any error.
        """
        path = (
            UrlBuilder(self.ORGANIZATIONS_PATH)
            .add_param("organizationKey", organization_key)
            .add_param("excludeEligibility", "true")
            .build()
        )
        try:
            response = await self._helper.get_api_subdomain(path)
            raw = response.body_as_string()
            dtos_raw = json.loads(raw)
            if not dtos_raw:
                return None
            dtos = [Organization.model_validate(item) for item in dtos_raw]
            return dtos[0].uuid_v4
        except Exception as e:  # noqa: BLE001
            _LOG.debug(
                "Could not retrieve organization UUID for key '%s': %s",
                organization_key,
                str(e),
            )
            return None

    async def list_organizations(self) -> list[Organization]:
        """List organizations the authenticated user is a member of.

        Only available on SonarQube Cloud.  Unlike ``get_organization_uuid_v4``,
        this does not swallow errors: HTTP failures propagate to the caller.
        """
        path = (
            UrlBuilder(self.ORGANIZATIONS_PATH)
            .add_param("excludeEligibility", "true")
            .build()
        )
        response = await self._helper.get_api_subdomain(path)
        raw = response.body_as_string()
        dtos_raw = json.loads(raw)
        if not dtos_raw:
            return []
        return [Organization.model_validate(item) for item in dtos_raw]
