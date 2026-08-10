# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for pull requests tools.

Ported from:
  tools/pullrequests/ListPullRequestsToolResponse.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class ListPullRequestsToolPullRequest(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    key: str
    title: str
    branch: str


class ListPullRequestsToolResponse(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    projectKey: str
    totalPullRequests: int
    pullRequests: list[ListPullRequestsToolPullRequest]
