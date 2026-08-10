# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for the SonarQube Metrics REST API.

Ported from:
  serverapi/metrics/response/SearchMetricsResponse.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class SearchMetric(BaseModel):
    """A single metric entry in the search response."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    id: str | None = None
    key: str
    name: str
    description: str | None = None
    domain: str | None = None
    type: str | None = None
    direction: int | None = None
    qualitative: bool | None = None
    hidden: bool | None = None
    custom: bool | None = None


class SearchMetricsResponse(BaseModel):
    """Response from ``GET /api/metrics/search``."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    metrics: list[SearchMetric]
    total: int
    p: int
    ps: int
