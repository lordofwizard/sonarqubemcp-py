# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for the SonarQube Quality Profiles REST API.

Ported from:
  serverapi/qualityprofiles/response/SearchResponse.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class QualityProfile(BaseModel):
    """A single quality profile in the search response."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    key: str


class SearchResponse(BaseModel):
    """Response from ``GET /api/qualityprofiles/search``."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    profiles: list[QualityProfile]
