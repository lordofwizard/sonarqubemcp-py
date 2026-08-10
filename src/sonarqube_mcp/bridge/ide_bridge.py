# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""SonarQubeIdeBridgeClient — HTTP client for the SonarQube for IDE bridge.

Ported from:
  bridge/SonarQubeIdeBridgeClient.java

The bridge is an external SonarQube for IDE process that exposes a local HTTP
API.  All calls go through a ``ServerApiHelper`` that is pre-configured with
the bridge endpoint (host.docker.internal or localhost, IDE port).
"""
from __future__ import annotations

import json
from dataclasses import dataclass

import structlog

from sonarqube_mcp.serverapi.helper import ServerApiHelper
from sonarqube_mcp.serverapi.url_builder import UrlBuilder

_LOG = structlog.get_logger(__name__)

JSON_CONTENT_TYPE = "application/json; charset=utf-8"

TOGGLE_AUTOMATIC_ANALYSIS_PATH = "/sonarlint/api/analysis/automatic/config"
ANALYSIS_FILES_PATH = "/sonarlint/api/analysis/files"
STATUS_PATH = "/sonarlint/api/status"


# ---------------------------------------------------------------------------
# Response / request data classes (port of Java records)
# ---------------------------------------------------------------------------


@dataclass
class TextRange:
    """Minimal text range returned by the bridge findings."""

    start_line: int
    end_line: int

    def get_start_line(self) -> int:
        return self.start_line

    def get_end_line(self) -> int:
        return self.end_line


@dataclass
class AnalyzeFileListIssueResponse:
    """Single finding returned by the bridge."""

    rule_key: str
    message: str
    severity: str | None = None
    file_path: str | None = None
    text_range: TextRange | None = None


@dataclass
class AnalyzeFileListResponse:
    """Container returned by the bridge for a file-list analysis request."""

    findings: list[AnalyzeFileListIssueResponse]


@dataclass
class ToggleAutomaticAnalysisResponse:
    """Response from the bridge toggle endpoint."""

    _successful: bool
    _error_message: str | None

    def is_successful(self) -> bool:
        return self._successful

    def error_message(self) -> str | None:
        return self._error_message


@dataclass
class _ToggleAutomaticAnalysisResponseError:
    message: str | None = None


# ---------------------------------------------------------------------------
# Client
# ---------------------------------------------------------------------------


class SonarQubeIdeBridgeClient:
    """HTTP client for the SonarQube for IDE bridge process.

    Constructor mirrors the Java class: receives a ``ServerApiHelper`` that is
    already wired to the bridge base URL.  All public methods are ``async def``.
    """

    def __init__(self, helper: ServerApiHelper) -> None:
        self._helper = helper

    async def is_available(self) -> bool:
        """Async version of ``is_available()`` for callers already in an event loop."""
        _LOG.info("Checking SonarQube for IDE availability", path=STATUS_PATH)
        try:
            response = await self._helper.raw_get(STATUS_PATH)
            ok = response.is_successful()
            _LOG.info(
                "SonarQube for IDE availability check",
                available=ok,
            )
            return ok
        except Exception as exc:  # noqa: BLE001
            _LOG.info(
                "SonarQube for IDE availability check failed",
                error=str(exc),
            )
            return False

    async def request_analyze_file_list(
        self, file_absolute_paths: list[str]
    ) -> AnalyzeFileListResponse | None:
        """Async implementation of ``request_analyze_file_list``."""
        request_body = json.dumps({"fileAbsolutePaths": file_absolute_paths})
        try:
            response = await self._helper.post(
                ANALYSIS_FILES_PATH, JSON_CONTENT_TYPE, request_body
            )
            raw = json.loads(response.body_as_string())
            findings: list[AnalyzeFileListIssueResponse] = []
            for item in raw.get("findings", []):
                tr_raw = item.get("textRange")
                text_range: TextRange | None = None
                if tr_raw is not None:
                    text_range = TextRange(
                        start_line=tr_raw.get("startLine", 0),
                        end_line=tr_raw.get("endLine", 0),
                    )
                findings.append(
                    AnalyzeFileListIssueResponse(
                        rule_key=item.get("ruleKey", ""),
                        message=item.get("message", ""),
                        severity=item.get("severity"),
                        file_path=item.get("filePath"),
                        text_range=text_range,
                    )
                )
            return AnalyzeFileListResponse(findings=findings)
        except Exception as exc:  # noqa: BLE001
            _LOG.error("Error requesting file analysis", error=str(exc))
            return None

    async def request_toggle_automatic_analysis(
        self, enabled: bool
    ) -> ToggleAutomaticAnalysisResponse:
        """Async implementation of ``request_toggle_automatic_analysis``."""
        url = UrlBuilder(TOGGLE_AUTOMATIC_ANALYSIS_PATH).add_param("enabled", enabled).build()
        try:
            response = await self._helper.post(url, JSON_CONTENT_TYPE, "")
            if response.is_successful():
                return ToggleAutomaticAnalysisResponse(
                    _successful=True, _error_message=None
                )
            error_message = "Failed to toggle automatic analysis. Check logs for details."
            try:
                error_obj = json.loads(response.body_as_string())
                msg = error_obj.get("message")
                if msg:
                    error_message = msg
            except (json.JSONDecodeError, AttributeError):
                pass
            return ToggleAutomaticAnalysisResponse(
                _successful=False, _error_message=error_message
            )
        except Exception as exc:  # noqa: BLE001
            _LOG.error("Error while toggling automatic analysis", error=str(exc))
            return ToggleAutomaticAnalysisResponse(
                _successful=False,
                _error_message=f"Failed to toggle automatic analysis: {exc}",
            )
