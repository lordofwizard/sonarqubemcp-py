# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for measures tools.

Ported from:
  tools/measures/GetComponentMeasuresToolResponse.java
  tools/measures/SearchFilesByCoverageToolResponse.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

# ---------------------------------------------------------------------------
# GetComponentMeasuresToolResponse
# ---------------------------------------------------------------------------


class GetComponentMeasuresToolResponseComponent(BaseModel):
    """Component information within the measures response."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    key: str = Field(description="Component key")
    name: str = Field(description="Component display name")
    qualifier: str = Field(
        description="Component qualifier (TRK for project, FIL for file, etc.)"
    )
    description: str | None = Field(None, description="Component description")
    language: str | None = Field(None, description="Programming language")
    path: str | None = Field(None, description="Component path")


class GetComponentMeasuresToolResponseMeasure(BaseModel):
    """A single measure entry."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    metric: str = Field(description="Metric key")
    value: str | None = Field(None, description="Measure value")


class GetComponentMeasuresToolResponseMetric(BaseModel):
    """Metric metadata."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    key: str = Field(description="Metric key")
    name: str = Field(description="Metric display name")
    description: str = Field(description="Metric description")
    domain: str = Field(description="Metric domain/category")
    type: str = Field(description="Metric value type")
    hidden: bool = Field(description="Whether the metric is hidden")
    custom: bool = Field(description="Whether this is a custom metric")


class GetComponentMeasuresToolResponse(BaseModel):
    """Response for get_component_measures tool."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    component: GetComponentMeasuresToolResponseComponent = Field(
        description="Component information"
    )
    measures: list[GetComponentMeasuresToolResponseMeasure] = Field(
        description="List of measures for the component"
    )
    metrics: list[GetComponentMeasuresToolResponseMetric] | None = Field(
        None, description="Metadata about the metrics"
    )


# ---------------------------------------------------------------------------
# SearchFilesByCoverageToolResponse
# ---------------------------------------------------------------------------


class SearchFilesByCoverageToolResponseProjectSummary(BaseModel):
    """Project-level coverage summary."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    coverage: float | None = Field(
        None, description="Overall project coverage percentage"
    )
    linesToCover: int | None = Field(
        None, description="Total lines to cover in the project"
    )
    uncoveredLines: int | None = Field(
        None, description="Total uncovered lines in the project"
    )


class SearchFilesByCoverageToolResponseFileWithCoverage(BaseModel):
    """A file with its coverage information."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    key: str = Field(description="File component key")
    path: str = Field(description="File path relative to project root")
    coverage: float | None = Field(
        None, description="Overall coverage percentage for this file"
    )
    lineCoverage: float | None = Field(
        None, description="Line coverage percentage"
    )
    branchCoverage: float | None = Field(
        None, description="Branch coverage percentage"
    )
    linesToCover: int | None = Field(
        None, description="Number of lines to cover"
    )
    uncoveredLines: int | None = Field(
        None, description="Number of uncovered lines"
    )
    conditionsToCover: int | None = Field(
        None, description="Number of conditions (branches) to cover"
    )
    uncoveredConditions: int | None = Field(
        None, description="Number of uncovered conditions"
    )


class SearchFilesByCoverageToolResponse(BaseModel):
    """Response for search_files_by_coverage tool."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    projectKey: str = Field(description="Project key")
    totalFiles: int = Field(description="Total number of files in the project")
    filesReturned: int = Field(
        description="Number of files returned in this response"
    )
    pageIndex: int = Field(description="Current page index")
    pageSize: int = Field(description="Page size")
    projectSummary: SearchFilesByCoverageToolResponseProjectSummary | None = Field(
        None, description="Project-level coverage summary"
    )
    files: list[SearchFilesByCoverageToolResponseFileWithCoverage] = Field(
        description="List of files with coverage information, sorted by coverage (ascending)"
    )
