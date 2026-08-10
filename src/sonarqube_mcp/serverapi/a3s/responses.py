# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for the A3S Analysis API.

Ported from:
  serverapi/a3s/response/AnalysisResponse.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class TextRange(BaseModel):
    """Line/offset text range within a file."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    start_line: int | None = Field(None, alias="startLine")
    end_line: int | None = Field(None, alias="endLine")
    start_offset: int | None = Field(None, alias="startOffset")
    end_offset: int | None = Field(None, alias="endOffset")


class Location(BaseModel):
    """A secondary location within a flow."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    text_range: TextRange | None = Field(None, alias="textRange")
    message: str | None = None
    file: str | None = None


class Flow(BaseModel):
    """A data or control flow associated with an issue."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    type: str | None = None
    description: str | None = None
    locations: list[Location] | None = None


class Issue(BaseModel):
    """A single analysis issue."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    id: str
    file_path: str | None = Field(None, alias="filePath")
    message: str
    rule: str
    text_range: TextRange | None = Field(None, alias="textRange")
    flows: list[Flow] | None = None


class PatchResult(BaseModel):
    """Differential patch result comparing issues before/after a change."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    new_issues: list[Issue] = Field(default_factory=list, alias="newIssues")
    matched_issues: list[Issue] = Field(default_factory=list, alias="matchedIssues")
    closed_issues: list[str] = Field(default_factory=list, alias="closedIssues")


class AnalysisError(BaseModel):
    """An error returned by the A3S analysis endpoint."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    code: str
    message: str


class AnalysisResponse(BaseModel):
    """Top-level response DTO for POST /a3s-analysis/analyses."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    id: str
    issues: list[Issue] = Field(default_factory=list)
    patch_result: PatchResult | None = Field(None, alias="patchResult")
    errors: list[AnalysisError] | None = None


class OrgConfigResponse(BaseModel):
    """Response DTO for GET /a3s-analysis/org-config/{organizationUuidV4}."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    id: str
    enabled: bool
    eligible: bool
