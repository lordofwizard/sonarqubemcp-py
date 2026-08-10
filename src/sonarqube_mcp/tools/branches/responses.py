# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for branches tools.

Ported from:
  tools/branches/ListBranchesToolCloudResponse.java
  tools/branches/ListBranchesToolServerResponse.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from sonarqube_mcp.tools.branches.enums import CloudBranchType, QualityGateStatus


class ListBranchesCloudBranch(BaseModel):
    """Cloud branch entry."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    name: str | None = None
    isMain: bool
    type: CloudBranchType | None = None
    qualityGateStatus: QualityGateStatus | None = None
    analysisDate: str | None = None
    branchId: str | None = None
    mergeBranch: str | None = None


class ListBranchesToolCloudResponse(BaseModel):
    """Response for list_branches on SonarQube Cloud."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    projectKey: str
    totalBranches: int
    branches: list[ListBranchesCloudBranch]


class ListBranchesServerBranch(BaseModel):
    """Server branch entry."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    name: str | None = None
    isMain: bool
    qualityGateStatus: QualityGateStatus | None = None
    analysisDate: str | None = None
    branchId: str | None = None


class ListBranchesToolServerResponse(BaseModel):
    """Response for list_branches on SonarQube Server."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    projectKey: str
    totalBranches: int
    branches: list[ListBranchesServerBranch]
