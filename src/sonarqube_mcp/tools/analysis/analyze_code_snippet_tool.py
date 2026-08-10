# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""AnalyzeCodeSnippetTool.

Ported from:
  tools/analysis/AnalyzeCodeSnippetTool.java

NOTE: The Java constructor takes (BackendService, ServerApiProvider,
CompletableFuture<Void> initFuture, String projectKey, Path workspacePath).
BackendService and CompletableFuture are Java-only SonarLint Core constructs
with no Python equivalent; they are dropped here.  execute() returns a failure
result with the SonarLintUnavailableError message instead of performing real
local analysis.  The schema/definition (TOOL_NAME, description, parameters) is
ported faithfully so MCP clients can still discover the tool.
"""
from __future__ import annotations

from pathlib import Path

from mcp.types import Tool as McpTool

from sonarqube_mcp.analysis.language_utils import get_valid_language_names
from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.slcore.exceptions import _UNAVAILABLE_MESSAGE
from sonarqube_mcp.tools.analysis.responses import AnalyzeCodeSnippetToolResponse
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.parameters import PROJECT_KEY
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder

_VALID_SCOPES: list[str] = ["MAIN", "TEST"]
_VALID_LANGUAGES: list[str] = get_valid_language_names()


class AnalyzeCodeSnippetTool(Tool):
    """Analyze a file or code snippet to identify code quality and security issues.

    In the Python port this tool's execute() always returns a failure because
    local SonarLint Core analysis is Java-only.  The schema is preserved so
    MCP clients can discover the tool and receive a clear error message.
    """

    TOOL_NAME: str = "analyze_code_snippet"
    PROJECT_KEY_PROPERTY: str = PROJECT_KEY
    FILE_PATH_PROPERTY: str = "filePath"
    FILE_CONTENT_PROPERTY: str = "fileContent"
    SNIPPET_PROPERTY: str = "codeSnippet"
    LANGUAGE_PROPERTY: str = "language"
    SCOPE_PROPERTY: str = "scope"

    def __init__(
        self,
        server_api_provider: ServerApiProvider,
        project_key: str | None,
        workspace_path: Path | None,
    ) -> None:
        # NOTE: Java also passes BackendService and CompletableFuture<Void>; both
        # are omitted here because SonarLint Core is Java-only and not available
        # in the Python port.  See §8 of PLAN.md.
        definition = _build_schema(project_key, workspace_path)
        super().__init__(definition, ToolCategory.ANALYSIS)
        self._server_api_provider = server_api_provider
        self._project_key = project_key
        self._workspace_path = workspace_path

    async def execute(self, arguments: _Arguments) -> _Result:
        # Local SonarLint Core analysis is not available in the Python port.
        # Return a clear failure message instead of attempting analysis.
        return _Result.failure(_UNAVAILABLE_MESSAGE)


def _build_schema(
    configured_project_key: str | None,
    configured_workspace_path: Path | None,
) -> McpTool:
    workspace_configured = configured_workspace_path is not None
    builder = (
        SchemaToolBuilder.for_output(AnalyzeCodeSnippetToolResponse)
        .set_name(AnalyzeCodeSnippetTool.TOOL_NAME)
        .set_title("SonarQube Code Analysis")
        .set_description(
            "Analyze a file or code snippet to identify code quality and security issues. "
            "Optionally provide a code snippet to filter issues — only issues within the snippet "
            "will be reported (snippet location is auto-detected). "
            "Always specify the language and the file scope (MAIN or TEST) for more accurate results."
        )
        .add_optional_project_key_property(
            AnalyzeCodeSnippetTool.PROJECT_KEY_PROPERTY, configured_project_key
        )
    )
    if workspace_configured:
        builder = builder.add_required_string_property(
            AnalyzeCodeSnippetTool.FILE_PATH_PROPERTY,
            "Project-relative path of the file to analyze (e.g., 'src/main/java/MyClass.java').",
        )
    else:
        builder = builder.add_required_string_property(
            AnalyzeCodeSnippetTool.FILE_CONTENT_PROPERTY,
            "Complete file content to analyze.",
        )
    return (
        builder.add_string_property(
            AnalyzeCodeSnippetTool.SNIPPET_PROPERTY,
            "Code snippet to filter issues - must match content within the analyzed file",
        )
        .add_enum_property(
            AnalyzeCodeSnippetTool.LANGUAGE_PROPERTY,
            _VALID_LANGUAGES,
            "Language of the code (e.g., 'java', 'python', 'ts', 'tsx', 'js', 'jsx')",
        )
        .add_enum_property(
            AnalyzeCodeSnippetTool.SCOPE_PROPERTY,
            _VALID_SCOPES,
            "Scope of the file: MAIN or TEST (default: MAIN)",
        )
        .set_read_only_hint()
        .build()
    )
