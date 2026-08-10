# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for the Organizations REST API.

Ported from the nested record ``OrganizationsApi.Organization`` in:
  serverapi/organizations/OrganizationsApi.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class Organization(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    id: str | None = None
    key: str | None = None
    name: str | None = None
    uuid_v4: str | None = Field(None, alias="uuidV4")
