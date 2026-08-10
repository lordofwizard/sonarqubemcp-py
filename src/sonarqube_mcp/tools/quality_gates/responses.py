# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for quality gates tools.

Ported from:
  tools/qualitygates/ListQualityGatesToolResponse.java
  tools/qualitygates/ProjectStatusToolResponse.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class ListQualityGatesToolResponseCondition(BaseModel):
    """A condition within a quality gate definition."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    metric: str = Field(description="Metric key")
    op: str = Field(description="Comparison operator")
    error: int = Field(description="Error threshold")


class ListQualityGatesToolResponseQualityGate(BaseModel):
    """A single quality gate."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    id: int | None = Field(None, description="Quality gate ID")
    name: str = Field(description="Quality gate name")
    isDefault: bool = Field(description="Whether this is the default quality gate")
    isBuiltIn: bool = Field(description="Whether this is a built-in quality gate")
    conditions: list[ListQualityGatesToolResponseCondition] | None = Field(
        None, description="List of conditions"
    )
    caycStatus: str | None = Field(None, description="Clean as You Code status")
    hasStandardConditions: bool | None = Field(
        None, description="Whether it has standard conditions"
    )
    hasMQRConditions: bool | None = Field(
        None, description="Whether it has MQR conditions"
    )
    isAiCodeSupported: bool | None = Field(
        None, description="Whether AI code is supported"
    )


class ListQualityGatesToolResponse(BaseModel):
    """Response for list_quality_gates tool."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    qualityGates: list[ListQualityGatesToolResponseQualityGate] = Field(
        description="List of quality gates"
    )


class ProjectStatusToolResponseCondition(BaseModel):
    """A single quality gate condition result."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    metricKey: str = Field(description="Metric key")
    status: str = Field(description="Condition status (OK, ERROR, etc.)")
    errorThreshold: str | None = Field(None, description="Error threshold value")
    actualValue: str | None = Field(None, description="Metric actual value")


class ProjectStatusToolResponse(BaseModel):
    """Response for get_project_quality_gate_status tool."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    status: str = Field(description="Overall quality gate status (OK, WARN, ERROR, etc.)")
    conditions: list[ProjectStatusToolResponseCondition] = Field(
        description="List of quality gate conditions"
    )
    ignoredConditions: bool | None = Field(
        None, description="Whether the quality gate is ignored"
    )
