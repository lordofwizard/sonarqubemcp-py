# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Request DTOs for the A3S Analysis API.

Ported from:
  serverapi/a3s/request/AnalysisCreationRequest.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class AnalysisCreationRequest(BaseModel):
    """Request body for POST /a3s-analysis/analyses."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    organization_key: str
    project_key: str
    branch_name: str | None = None
    file_path: str
    file_content: str
    file_scope: str | None = None
