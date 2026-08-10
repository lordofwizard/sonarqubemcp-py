# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""GetScmInfoTool.

Ported from:
  tools/sources/GetScmInfoTool.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.serverapi.sources.responses import ScmResponse
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder
from sonarqube_mcp.tools.sources.responses import (
    GetScmInfoToolResponse,
    GetScmInfoToolResponseScmLine,
)


class GetScmInfoTool(Tool):
    """Get SCM information of source files."""

    TOOL_NAME: str = "get_scm_info"
    KEY_PROPERTY: str = "key"
    COMMITS_BY_LINE_PROPERTY: str = "commits_by_line"
    FROM_PROPERTY: str = "from"
    TO_PROPERTY: str = "to"

    def __init__(self, server_api_provider: ServerApiProvider) -> None:
        definition = (
            SchemaToolBuilder.for_output(GetScmInfoToolResponse)
            .set_name(self.TOOL_NAME)
            .set_title("Get SonarQube SCM Information")
            .set_description(
                "Get SCM information of source files. Requires See Source Code permission on file's project"
            )
            .add_required_string_property(
                self.KEY_PROPERTY, "File key (e.g. my_project:src/foo/Bar.php)"
            )
            .add_boolean_property(
                self.COMMITS_BY_LINE_PROPERTY,
                "Group lines by SCM commit if value is false, else display commits for each line (true/false)",
            )
            .add_number_property(self.FROM_PROPERTY, "First line to return. Starts at 1")
            .add_number_property(self.TO_PROPERTY, "Last line to return (inclusive)")
            .set_read_only_hint()
            .build()
        )
        super().__init__(definition, ToolCategory.SOURCES)
        self._server_api_provider = server_api_provider

    async def execute(self, arguments: _Arguments) -> _Result:
        key = arguments.get_string_or_throw(self.KEY_PROPERTY)
        commits_by_line = arguments.get_optional_boolean(self.COMMITS_BY_LINE_PROPERTY)
        from_ = arguments.get_optional_integer(self.FROM_PROPERTY)
        to = arguments.get_optional_integer(self.TO_PROPERTY)

        try:
            server_api = await self._server_api_provider.get()
            scm_info = await server_api.sources_api().get_scm_info(
                key=key, commits_by_line=commits_by_line, from_=from_, to=to
            )
            tool_response = _build_structured_content(scm_info)
            return _Result.success(tool_response)
        except Exception as e:  # noqa: BLE001
            return _Result.failure(f"Failed to retrieve SCM information: {e}")


def _build_structured_content(scm_response: ScmResponse) -> GetScmInfoToolResponse:
    scm_lines = [
        GetScmInfoToolResponseScmLine(
            lineNumber=line.line_number,
            author=line.author,
            datetime=line.datetime,
            revision=line.revision,
        )
        for line in scm_response.get_scm_lines()
    ]
    return GetScmInfoToolResponse(scmLines=scm_lines)
