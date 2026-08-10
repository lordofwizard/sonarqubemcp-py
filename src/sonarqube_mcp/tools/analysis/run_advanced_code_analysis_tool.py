# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""RunAdvancedCodeAnalysisTool.

Ported from:
  tools/analysis/RunAdvancedCodeAnalysisTool.java

This tool calls the A3S REST API (server-side engine) — that path is ported
faithfully.  Any code path that would require BackendService.analyze*() (local
SonarLint Core) raises SonarLintUnavailableError; in this tool there is no such
path (A3S is a pure REST call), so no stub is needed for the hot path.
"""
from __future__ import annotations

from pathlib import Path

import structlog
from mcp.types import Tool as McpTool

from sonarqube_mcp.serverapi.a3s.requests import AnalysisCreationRequest
from sonarqube_mcp.serverapi.a3s.responses import AnalysisResponse
from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.tools.analysis.responses import (
    RunAdvancedCodeAnalysisError,
    RunAdvancedCodeAnalysisFlow,
    RunAdvancedCodeAnalysisIssue,
    RunAdvancedCodeAnalysisLocation,
    RunAdvancedCodeAnalysisPatchResult,
    RunAdvancedCodeAnalysisTextRange,
    RunAdvancedCodeAnalysisToolResponse,
)
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.branch_pr_context import BRANCH_PROPERTY
from sonarqube_mcp.tools.parameters import PROJECT_KEY
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder

_LOG = structlog.get_logger(__name__)

_VALID_FILE_SCOPES: list[str] = ["MAIN", "TEST"]


class RunAdvancedCodeAnalysisTool(Tool):
    """Run advanced code analysis on a single file using SonarQube Cloud's A3S engine."""

    TOOL_NAME: str = "run_advanced_code_analysis"
    PROJECT_KEY_PROPERTY: str = PROJECT_KEY
    BRANCH_PROPERTY: str = BRANCH_PROPERTY
    FILE_PATH_PROPERTY: str = "filePath"
    FILE_CONTENT_PROPERTY: str = "fileContent"
    FILE_SCOPE_PROPERTY: str = "fileScope"

    def __init__(
        self,
        server_api_provider: ServerApiProvider,
        project_key: str | None,
        workspace_path: Path,
    ) -> None:
        definition = _build_schema(project_key)
        super().__init__(definition, ToolCategory.ANALYSIS)
        self._server_api_provider = server_api_provider
        self._project_key = project_key
        self._workspace_path = workspace_path

    async def execute(self, arguments: _Arguments) -> _Result:
        server_api = await self._server_api_provider.get()
        organization_key = server_api.get_organization()
        if organization_key is None:
            raise IllegalStateError(
                "run_advanced_code_analysis requires an organization to be configured "
                "in MCP (SONARQUBE_ORG)."
            )

        try:
            file_content = Tool.resolve_file_content(
                self._workspace_path,
                arguments,
                self.FILE_PATH_PROPERTY,
                self.FILE_CONTENT_PROPERTY,
            )
        except OSError as exc:
            return _Result.failure(f"Could not read file: {exc}")
        except (ValueError, IllegalArgumentError) as exc:
            return _Result.failure(str(exc))

        scope = arguments.get_enum_or_default(
            self.FILE_SCOPE_PROPERTY, _VALID_FILE_SCOPES, "MAIN"
        )
        request = _extract_request(
            arguments, self._project_key, organization_key, scope, file_content
        )
        response = await server_api.a3s_analysis_api().analyze(request)
        tool_response = _build_structured_content(response)
        return _Result.success(tool_response)


class IllegalStateError(Exception):
    """Mirrors Java IllegalStateException for missing configuration."""


class IllegalArgumentError(Exception):
    """Mirrors Java IllegalArgumentException for bad arguments."""


async def is_a3s_enabled(
    api: object,
    uuid_v4: str | None,
    org_key: str,
) -> bool:
    """Return True when A3S is enabled for the organisation.

    Mirrors Java ``RunAdvancedCodeAnalysisTool.isA3sEnabled``.
    Made async in the Python port because ``get_a3s_org_config`` is async.

    Parameters
    ----------
    api:
        A ``ServerApi`` instance (typed as object to avoid circular import;
        the caller supplies the concrete type).
    uuid_v4:
        Organisation UUID v4, or None if not yet resolved.
    org_key:
        Human-readable organisation key (used only in log messages).
    """
    from sonarqube_mcp.serverapi.server_api import ServerApi  # local import avoids circular dep

    if not isinstance(api, ServerApi):
        raise TypeError(f"Expected ServerApi, got {type(api)}")

    if uuid_v4 is None:
        _LOG.debug(
            "A3S entitlement check: could not resolve UUID for org — falling back to standard analysis",
            org_key=org_key,
        )
        return False

    config = await api.a3s_analysis_api().get_a3s_org_config(uuid_v4)

    if config is None:
        _LOG.debug(
            "A3S entitlement check: could not retrieve org config — falling back to standard analysis",
            org_key=org_key,
        )
        return False

    if not config.enabled:
        _LOG.debug(
            "A3S entitlement check: advanced analysis is not enabled for org",
            org_key=org_key,
        )
    return config.enabled


def _extract_request(
    arguments: _Arguments,
    configured_project_key: str | None,
    organization_key: str,
    scope: str,
    file_content: str,
) -> AnalysisCreationRequest:
    return AnalysisCreationRequest(
        organization_key=organization_key,
        project_key=arguments.get_project_key_with_fallback(
            RunAdvancedCodeAnalysisTool.PROJECT_KEY_PROPERTY, configured_project_key
        ),
        branch_name=arguments.get_string_or_throw(RunAdvancedCodeAnalysisTool.BRANCH_PROPERTY),
        file_path=arguments.get_string_or_throw(RunAdvancedCodeAnalysisTool.FILE_PATH_PROPERTY),
        file_content=file_content,
        file_scope=scope,
    )


def _build_structured_content(
    response: AnalysisResponse,
) -> RunAdvancedCodeAnalysisToolResponse:
    issues = [_map_issue(i) for i in response.issues]

    patch_result: RunAdvancedCodeAnalysisPatchResult | None = None
    if response.patch_result is not None:
        patch_result = RunAdvancedCodeAnalysisPatchResult(
            newIssues=[_map_issue(i) for i in response.patch_result.new_issues],
            matchedIssues=[_map_issue(i) for i in response.patch_result.matched_issues],
            closedIssues=list(response.patch_result.closed_issues),
        )

    analysis_errors: list[RunAdvancedCodeAnalysisError] | None = None
    if response.errors:
        analysis_errors = [
            RunAdvancedCodeAnalysisError(code=e.code, message=e.message)
            for e in response.errors
        ]

    return RunAdvancedCodeAnalysisToolResponse(
        issues=issues,
        patchResult=patch_result,
        analysisErrors=analysis_errors,
    )


def _map_issue(issue: object) -> RunAdvancedCodeAnalysisIssue:
    from sonarqube_mcp.serverapi.a3s.responses import Issue as ApiIssue

    assert isinstance(issue, ApiIssue)
    text_range: RunAdvancedCodeAnalysisTextRange | None = None
    if issue.text_range is not None:
        start = issue.text_range.start_line
        end = issue.text_range.end_line
        if start is not None and end is not None:
            text_range = RunAdvancedCodeAnalysisTextRange(startLine=start, endLine=end)

    flows: list[RunAdvancedCodeAnalysisFlow] | None = None
    if issue.flows:
        flows = [_map_flow(f) for f in issue.flows]

    return RunAdvancedCodeAnalysisIssue(
        id=issue.id,
        filePath=issue.file_path,
        message=issue.message,
        rule=issue.rule,
        textRange=text_range,
        flows=flows,
    )


def _map_flow(flow: object) -> RunAdvancedCodeAnalysisFlow:
    from sonarqube_mcp.serverapi.a3s.responses import Flow as ApiFlow

    assert isinstance(flow, ApiFlow)
    locations: list[RunAdvancedCodeAnalysisLocation] | None = None
    if flow.locations:
        locations = [_map_location(loc) for loc in flow.locations]
    return RunAdvancedCodeAnalysisFlow(
        type=flow.type,
        description=flow.description,
        locations=locations,
    )


def _map_location(location: object) -> RunAdvancedCodeAnalysisLocation:
    from sonarqube_mcp.serverapi.a3s.responses import Location as ApiLocation

    assert isinstance(location, ApiLocation)
    text_range: RunAdvancedCodeAnalysisTextRange | None = None
    if location.text_range is not None:
        start = location.text_range.start_line
        end = location.text_range.end_line
        if start is not None and end is not None:
            text_range = RunAdvancedCodeAnalysisTextRange(startLine=start, endLine=end)
    return RunAdvancedCodeAnalysisLocation(
        textRange=text_range,
        message=location.message,
        file=location.file,
    )


def _build_schema(configured_project_key: str | None) -> McpTool:
    return (
        SchemaToolBuilder.for_output(RunAdvancedCodeAnalysisToolResponse)
        .set_name(RunAdvancedCodeAnalysisTool.TOOL_NAME)
        .set_title("SonarQube Advanced Code Analysis")
        .set_description(
            "Run advanced code analysis on a single file using SonarQube Cloud's server-side engine. "
            "Identifies code quality and security issues, leveraging the project's full analysis context "
            "for deeper cross-file detection. "
            "Always specify the file scope (MAIN or TEST) for more accurate results."
        )
        .add_project_key_property(
            RunAdvancedCodeAnalysisTool.PROJECT_KEY_PROPERTY, configured_project_key
        )
        .add_required_string_property(
            RunAdvancedCodeAnalysisTool.BRANCH_PROPERTY,
            "The branch name used to retrieve the latest analysis context from SonarQube Cloud.",
        )
        .add_required_string_property(
            RunAdvancedCodeAnalysisTool.FILE_PATH_PROPERTY,
            "Project-relative path of the file to analyze (e.g., 'src/main/java/MyClass.java').",
        )
        .add_enum_property(
            RunAdvancedCodeAnalysisTool.FILE_SCOPE_PROPERTY,
            _VALID_FILE_SCOPES,
            "Scope of the file: MAIN or TEST (default: MAIN).",
        )
        .set_read_only_hint()
        .build()
    )
