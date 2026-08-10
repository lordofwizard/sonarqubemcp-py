# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
from sonarqube_mcp.serverapi.pullrequests.api import PullRequestsApi
from sonarqube_mcp.serverapi.pullrequests.responses import PullRequest, PullRequestsListResponse

__all__ = ["PullRequest", "PullRequestsApi", "PullRequestsListResponse"]
