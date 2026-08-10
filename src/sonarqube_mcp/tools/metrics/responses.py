# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for metrics tools.

Ported from:
  tools/metrics/SearchMetricsToolResponse.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class SearchMetricsToolResponseMetric(BaseModel):
    """A single metric entry."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    id: str = Field(description="Metric unique identifier")
    key: str = Field(description="Metric key")
    name: str = Field(description="Metric display name")
    description: str | None = Field(None, description="Metric description")
    domain: str | None = Field(None, description="Metric domain/category")
    type: str = Field(description="Metric value type")
    hidden: bool = Field(description="Whether the metric is hidden")
    custom: bool = Field(description="Whether this is a custom metric")


class SearchMetricsToolResponse(BaseModel):
    """Response for search_metrics tool."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    metrics: list[SearchMetricsToolResponseMetric] = Field(
        description="List of metrics matching the search"
    )
    total: int = Field(description="Total number of metrics")
    page: int = Field(description="Current page number")
    pageSize: int = Field(description="Number of items per page")
