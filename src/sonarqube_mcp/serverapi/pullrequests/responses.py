# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for the Pull Requests REST API.

Ported from:
  serverapi/pullrequests/response/PullRequestsListResponse.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class PullRequest(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    key: str | None = None
    title: str | None = None
    branch: str | None = None


class PullRequestsListResponse(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    pull_requests: list[PullRequest] | None = Field(None, alias="pullRequests")
