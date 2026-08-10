# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""ListPullRequestsTool.

Ported from:
  tools/pullrequests/ListPullRequestsTool.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.parameters import PROJECT_KEY
from sonarqube_mcp.tools.pullrequests.responses import (
    ListPullRequestsToolPullRequest,
    ListPullRequestsToolResponse,
)
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder


class ListPullRequestsTool(Tool):
    """List all pull requests for a project."""

    TOOL_NAME: str = "list_pull_requests"
    PROJECT_KEY_PROPERTY: str = PROJECT_KEY

    def __init__(
        self,
        server_api_provider: ServerApiProvider,
        configured_project_key: str | None,
    ) -> None:
        definition = (
            SchemaToolBuilder.for_output(ListPullRequestsToolResponse)
            .set_name(self.TOOL_NAME)
            .set_title("List SonarQube Pull Requests")
            .set_description(
                "List all pull requests for a project. "
                "Use this tool to discover pull requests for PR-decorated analysis "
                "(coverage, issues, quality gate on new code). "
                "Returns the pull request key/ID and source branch for each PR, which can be used "
                "with other tools that accept a pullRequest parameter. "
                "For branch-based analysis without pull requests, use list_branches instead."
            )
            .add_project_key_property(self.PROJECT_KEY_PROPERTY, configured_project_key)
            .set_read_only_hint()
            .build()
        )
        super().__init__(definition, ToolCategory.PROJECTS)
        self._server_api_provider = server_api_provider
        self._configured_project_key = configured_project_key

    async def execute(self, arguments: _Arguments) -> _Result:
        project_key = arguments.get_project_key_with_fallback(
            self.PROJECT_KEY_PROPERTY, self._configured_project_key
        )
        api = await self._server_api_provider.get()
        response = await api.pull_requests_api().list_pull_requests(project_key)

        pull_requests = [
            ListPullRequestsToolPullRequest(
                key=pr.key or "",
                title=pr.title or "",
                branch=pr.branch or "",
            )
            for pr in (response.pull_requests or [])
        ]

        tool_response = ListPullRequestsToolResponse(
            projectKey=project_key,
            totalPullRequests=len(pull_requests),
            pullRequests=pull_requests,
        )
        return _Result.success(tool_response)
