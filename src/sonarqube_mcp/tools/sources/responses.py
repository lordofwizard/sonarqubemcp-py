# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for sources tools.

Ported from:
  tools/sources/GetScmInfoToolResponse.java
  tools/sources/GetRawSourceToolResponse.java
  tools/sources/GetFileCoverageDetailsToolResponse.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

# ---------------------------------------------------------------------------
# GetScmInfoToolResponse
# ---------------------------------------------------------------------------


class GetScmInfoToolResponseScmLine(BaseModel):
    """SCM information for a single line."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    lineNumber: int = Field(description="Line number in the file")
    author: str = Field(description="Author who last modified this line")
    datetime: str = Field(description="Date and time of last modification")
    revision: str = Field(description="SCM revision/commit identifier")


class GetScmInfoToolResponse(BaseModel):
    """Response for get_scm_info tool."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    scmLines: list[GetScmInfoToolResponseScmLine] = Field(
        description="SCM information for each line"
    )


# ---------------------------------------------------------------------------
# GetRawSourceToolResponse
# ---------------------------------------------------------------------------


class GetRawSourceToolResponse(BaseModel):
    """Response for get_raw_source tool."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    fileKey: str = Field(description="The file key")
    sourceCode: str = Field(description="The raw source code content")


# ---------------------------------------------------------------------------
# GetFileCoverageDetailsToolResponse
# ---------------------------------------------------------------------------


class GetFileCoverageDetailsToolResponseCoverageSummary(BaseModel):
    """Coverage summary for a file."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    totalLines: int = Field(description="Total number of lines in the file")
    coverableLines: int = Field(description="Number of coverable lines (executable code)")
    coveredLines: int = Field(description="Number of lines covered by tests")
    uncoveredLines: int = Field(description="Number of lines not covered by tests")
    lineCoveragePercent: float = Field(description="Line coverage percentage")
    totalConditions: int = Field(
        description="Total number of conditions (branches) to cover"
    )
    coveredConditions: int = Field(description="Number of conditions covered by tests")
    uncoveredConditions: int = Field(
        description="Number of conditions not covered by tests"
    )
    branchCoveragePercent: float = Field(description="Branch coverage percentage")


class GetFileCoverageDetailsToolResponseUncoveredLine(BaseModel):
    """An uncovered line."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    lineNumber: int = Field(description="Line number (1-based)")


class GetFileCoverageDetailsToolResponsePartiallyConditionalLine(BaseModel):
    """A line with partially covered branches."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    lineNumber: int = Field(description="Line number (1-based)")
    totalConditions: int = Field(
        description="Total number of conditions (branches) on this line"
    )
    coveredConditions: int = Field(description="Number of conditions covered by tests")
    uncoveredConditions: int = Field(
        description="Number of conditions not covered by tests"
    )


class GetFileCoverageDetailsToolResponse(BaseModel):
    """Response for get_file_coverage_details tool."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    fileKey: str = Field(description="File component key")
    filePath: str | None = Field(None, description="File path")
    summary: GetFileCoverageDetailsToolResponseCoverageSummary = Field(
        description="Coverage summary for this file"
    )
    uncoveredLines: list[GetFileCoverageDetailsToolResponseUncoveredLine] = Field(
        description="List of uncovered lines (lines that have never been executed by tests)"
    )
    partiallyConditionalLines: list[
        GetFileCoverageDetailsToolResponsePartiallyConditionalLine
    ] = Field(description="List of lines with partially covered branches/conditions")
