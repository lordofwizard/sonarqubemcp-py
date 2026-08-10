# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""ResolvedOrganization — SonarQube Cloud org key + UUID v4 resolved for a session.

Ported from:
  serverapi/organizations/ResolvedOrganization.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from sonarqube_mcp.serverapi.organizations.responses import Organization


class ResolvedOrganization(BaseModel):
    """SonarQube Cloud organization key and UUID v4 resolved for the current stdio session.

    ``uuid_v4`` is present when known from ``OrganizationsApi.list_organizations()``;
    otherwise it is fetched on demand.
    """

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    key: str
    uuid_v4: str | None = None

    @classmethod
    def from_key(cls, key: str) -> ResolvedOrganization:
        return cls(key=key, uuid_v4=None)

    @classmethod
    def from_organization(cls, organization: Organization) -> ResolvedOrganization:
        return cls(key=organization.key or "", uuid_v4=organization.uuid_v4)
