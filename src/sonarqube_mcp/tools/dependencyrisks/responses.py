# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for dependency risks tools.

Ported from:
  tools/dependencyrisks/SearchDependencyRisksToolResponse.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class SearchDependencyRisksRelease(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    packageName: str
    version: str
    packageManager: str
    newlyIntroduced: bool | None = None
    directSummary: bool | None = None


class SearchDependencyRisksAssignee(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    name: str


class SearchDependencyRisksIssueRelease(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    key: str
    severity: str
    type: str
    quality: str
    status: str
    createdAt: str
    vulnerabilityId: str | None = None
    cvssScore: str | None = None
    release: SearchDependencyRisksRelease | None = None
    assignee: SearchDependencyRisksAssignee | None = None


class SearchDependencyRisksPaging(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    pageIndex: int
    pageSize: int
    total: int


class SearchDependencyRisksToolResponse(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    issuesReleases: list[SearchDependencyRisksIssueRelease]
    paging: SearchDependencyRisksPaging
