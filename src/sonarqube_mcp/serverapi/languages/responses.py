# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for the SonarQube Languages REST API.

Ported from:
  serverapi/languages/response/ListResponse.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class Language(BaseModel):
    """A single language entry."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    key: str
    name: str


class ListResponse(BaseModel):
    """Response from ``GET /api/languages/list``."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    languages: list[Language]
