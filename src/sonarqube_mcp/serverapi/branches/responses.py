# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for the Project Branches REST API.

Ported from:
  serverapi/branches/response/BranchesListResponse.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class Status(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    quality_gate_status: str | None = Field(None, alias="qualityGateStatus")


class Branch(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    name: str | None = None
    is_main: bool = Field(False, alias="isMain")
    type: str | None = None
    status: Status | None = None
    analysis_date: str | None = Field(None, alias="analysisDate")
    branch_id: str | None = Field(None, alias="branchId")
    merge_branch: str | None = Field(None, alias="mergeBranch")


class BranchesListResponse(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    branches: list[Branch] | None = None
