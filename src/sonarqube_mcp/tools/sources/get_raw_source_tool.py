# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""GetRawSourceTool.

Ported from:
  tools/sources/GetRawSourceTool.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.branch_pr_context import BranchPullRequestContext
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder
from sonarqube_mcp.tools.sources.responses import GetRawSourceToolResponse


class GetRawSourceTool(Tool):
    """Get source code as raw text."""

    TOOL_NAME: str = "get_raw_source"
    KEY_PROPERTY: str = "key"
    BRANCH_PROPERTY: str = BranchPullRequestContext.BRANCH_PROPERTY
    PULL_REQUEST_PROPERTY: str = BranchPullRequestContext.PULL_REQUEST_PROPERTY

    def __init__(self, server_api_provider: ServerApiProvider) -> None:
        definition = (
            SchemaToolBuilder.for_output(GetRawSourceToolResponse)
            .set_name(self.TOOL_NAME)
            .set_title("Get SonarQube Raw Source Code")
            .set_description(
                "Get source code as raw text. Requires 'See Source Code' permission on file."
            )
            .add_required_string_property(
                self.KEY_PROPERTY, "File key (e.g. my_project:src/foo/Bar.php)"
            )
            .add_branch_and_pull_request_properties()
            .set_read_only_hint()
            .build()
        )
        super().__init__(definition, ToolCategory.SOURCES)
        self._server_api_provider = server_api_provider

    async def execute(self, arguments: _Arguments) -> _Result:
        key = arguments.get_string_or_throw(self.KEY_PROPERTY)
        branch_pull_request = BranchPullRequestContext.from_arguments(arguments)
        validation_error = branch_pull_request.validation_error()
        if validation_error is not None:
            return validation_error

        try:
            server_api = await self._server_api_provider.get()
            raw_source = await server_api.sources_api().get_raw_source(
                key=key,
                branch=branch_pull_request.branch,
                pull_request=branch_pull_request.pull_request,
            )
            response = GetRawSourceToolResponse(fileKey=key, sourceCode=raw_source)
            return _Result.success(response)
        except Exception as e:  # noqa: BLE001
            return _Result.failure(f"Failed to retrieve source code: {e}")
