# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""AnalyzeFileListTool.

Ported from:
  tools/analysis/AnalyzeFileListTool.java

This tool delegates to SonarQube for IDE (an external IDE plugin process)
via the SonarQubeIdeBridgeClient.
"""
from __future__ import annotations

import structlog

from sonarqube_mcp.bridge.ide_bridge import (
    AnalyzeFileListResponse,
    SonarQubeIdeBridgeClient,
)
from sonarqube_mcp.tools.analysis.responses import (
    AnalyzeFileListFinding,
    AnalyzeFileListTextRange,
    AnalyzeFileListToolResponse,
)
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder

_LOG = structlog.get_logger(__name__)


class AnalyzeFileListTool(Tool):
    """Analyze files using SonarQube for IDE.

    Delegates to an externally running SonarQube for IDE instance via
    the bridge client.  If the bridge is unavailable, returns a failure.
    """

    TOOL_NAME: str = "analyze_file_list"
    FILE_ABSOLUTE_PATHS_PROPERTY: str = "file_absolute_paths"

    def __init__(self, bridge_client: SonarQubeIdeBridgeClient) -> None:
        definition = (
            SchemaToolBuilder.for_output(AnalyzeFileListToolResponse)
            .set_name(self.TOOL_NAME)
            .set_title("SonarQube for IDE File Analysis")
            .set_description(
                "Analyze files in the current working directory using SonarQube for IDE. "
                "This tool connects to a running SonarQube for IDE instance to perform "
                "code quality analysis on a list of files."
            )
            .add_array_property(
                self.FILE_ABSOLUTE_PATHS_PROPERTY,
                "string",
                "List of absolute file paths to analyze",
            )
            .set_read_only_hint()
            .build()
        )
        super().__init__(definition, ToolCategory.ANALYSIS)
        self._bridge_client = bridge_client

    async def execute(self, arguments: _Arguments) -> _Result:
        if not await self._bridge_client.is_available():
            return _Result.failure(
                "SonarQube for IDE is not available. "
                "Please ensure SonarQube for IDE is running."
            )

        file_absolute_paths = arguments.get_string_list_or_throw(
            self.FILE_ABSOLUTE_PATHS_PROPERTY
        )
        if not file_absolute_paths:
            return _Result.failure(
                f"No files provided to analyze. Please provide a list of file paths "
                f"using the '{self.FILE_ABSOLUTE_PATHS_PROPERTY}' property."
            )

        _LOG.info("Starting SonarQube for IDE analysis")

        analysis_result = await self._bridge_client.request_analyze_file_list(
            file_absolute_paths
        )
        if not analysis_result:
            return _Result.failure(
                "Failed to request analysis of the list of files. Check logs for details."
            )

        tool_response = _build_structured_content(analysis_result)
        _LOG.info("Returning success result to MCP client")
        return _Result.success(tool_response)


def _build_structured_content(results: AnalyzeFileListResponse) -> AnalyzeFileListToolResponse:
    findings: list[AnalyzeFileListFinding] = []
    for f in results.findings:
        text_range: AnalyzeFileListTextRange | None = None
        if f.text_range is not None:
            text_range = AnalyzeFileListTextRange(
                startLine=f.text_range.get_start_line(),
                endLine=f.text_range.get_end_line(),
            )
        findings.append(
            AnalyzeFileListFinding(
                ruleKey=f.rule_key,
                severity=f.severity,
                message=f.message,
                filePath=f.file_path,
                textRange=text_range,
            )
        )
    return AnalyzeFileListToolResponse(
        findings=findings,
        findingsCount=len(findings),
    )
