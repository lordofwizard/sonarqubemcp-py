# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""ListLanguagesTool.

Ported from:
  tools/languages/ListLanguagesTool.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.languages.responses import ListResponse
from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.languages.responses import (
    ListLanguagesToolResponse,
    ListLanguagesToolResponseLanguage,
)
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder


class ListLanguagesTool(Tool):
    """List all programming languages supported in this instance."""

    TOOL_NAME: str = "list_languages"
    QUERY_PROPERTY: str = "q"

    def __init__(self, server_api_provider: ServerApiProvider) -> None:
        definition = (
            SchemaToolBuilder.for_output(ListLanguagesToolResponse)
            .set_name(self.TOOL_NAME)
            .set_title("List SonarQube Supported Languages")
            .set_description("List all programming languages supported in this instance")
            .add_string_property(
                self.QUERY_PROPERTY,
                "Optional pattern to match language keys/names against",
            )
            .set_read_only_hint()
            .build()
        )
        super().__init__(definition, ToolCategory.LANGUAGES)
        self._server_api_provider = server_api_provider

    async def execute(self, arguments: _Arguments) -> _Result:
        query = arguments.get_optional_string(self.QUERY_PROPERTY)
        server_api = await self._server_api_provider.get()
        response = await server_api.languages_api().list(query)
        tool_response = _build_structured_content(response)
        return _Result.success(tool_response)


def _build_structured_content(response: ListResponse) -> ListLanguagesToolResponse:
    languages = [
        ListLanguagesToolResponseLanguage(key=lang.key, name=lang.name)
        for lang in response.languages
    ]
    return ListLanguagesToolResponse(languages=languages)
