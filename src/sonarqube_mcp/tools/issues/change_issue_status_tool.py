# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""ChangeIssueStatusTool.

Ported from:
  tools/issues/ChangeIssueStatusTool.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.issues.api import Transition
from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.issues.responses import ChangeIssueStatusToolResponse
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder

_VALID_STATUSES = ["accept", "falsepositive", "reopen"]

KEY_PROPERTY = "key"
STATUS_PROPERTY = "status"


class ChangeIssueStatusTool(Tool):
    """Change the status of a SonarQube issue."""

    TOOL_NAME: str = "change_sonar_issue_status"

    def __init__(self, server_api_provider: ServerApiProvider) -> None:
        definition = (
            SchemaToolBuilder.for_output(ChangeIssueStatusToolResponse)
            .set_name(self.TOOL_NAME)
            .set_title("Change SonarQube Issue Status")
            .set_description(
                'Change the status of an issue. This tool can be used to change the status of an issue to "accept", '
                '"falsepositive" or to "reopen" an issue.\n'
                'An example request could be: I would like to accept the issue having the key "AX-HMISMFixnZED"'
            )
            .add_required_string_property(KEY_PROPERTY, "The key of the issue which status should be changed")
            .add_required_enum_property(STATUS_PROPERTY, _VALID_STATUSES, "The new status of the issue")
            .build()
        )
        super().__init__(definition, ToolCategory.ISSUES)
        self._server_api_provider = server_api_provider

    async def execute(self, arguments: _Arguments) -> _Result:
        key = arguments.get_string_or_throw(KEY_PROPERTY)
        status_string = arguments.get_enum_or_throw(STATUS_PROPERTY, _VALID_STATUSES)
        transition = Transition.from_status(status_string)
        if transition is None:
            return _Result.failure("Status is unknown: " + status_string)

        server_api = await self._server_api_provider.get()
        await server_api.issues_api().do_transition(key, transition)

        message = "The issue status was successfully changed."
        response = ChangeIssueStatusToolResponse(
            success=True,
            message=message,
            issueKey=key,
            newStatus=status_string,
        )
        return _Result.success(response)
