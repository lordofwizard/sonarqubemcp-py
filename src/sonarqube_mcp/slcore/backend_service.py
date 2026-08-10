# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""BackendService stub — replaces the Java SonarLint Core RPC backend.

Every method that would invoke the SonarLint Core analyzer JAR raises
``SonarLintUnavailableError``.  Lifecycle methods (initialize, shutdown,
notify_*) are no-ops that log at INFO.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from sonarqube_mcp.slcore.analyzers import AnalyzersAndLanguagesEnabled
from sonarqube_mcp.slcore.exceptions import SonarLintUnavailableError

# Re-export for compatibility
__all__ = ["AnalyzersAndLanguagesEnabled", "BackendService"]

logger = logging.getLogger(__name__)

PROJECT_ID = "sonarqube-mcp-server"


class BackendService:
    """Stub implementation of the SonarLint Core backend.

    All analyzer-touching methods raise ``SonarLintUnavailableError``.
    Lifecycle and telemetry methods are no-ops logged at INFO level.
    """

    def __init__(self, mcp_configuration: Any = None) -> None:
        """Accept optional McpServerLaunchConfiguration; all fields are ignored in the stub."""
        self._is_initialized = False

    # ------------------------------------------------------------------ #
    # Lifecycle — no-ops                                                   #
    # ------------------------------------------------------------------ #

    def initialize(self, analyzers: AnalyzersAndLanguagesEnabled) -> None:
        """No-op: SonarLint Core unavailable in Python port; initialize is a no-op."""
        logger.info("SonarLint Core unavailable in Python port; initialize is a no-op")
        self._is_initialized = True

    def restart_with_analyzers(self, analyzers: AnalyzersAndLanguagesEnabled) -> None:
        """No-op: SonarLint Core unavailable in Python port; restart_with_analyzers is a no-op."""
        logger.info(
            "SonarLint Core unavailable in Python port; restart_with_analyzers is a no-op"
        )

    def shutdown(self) -> None:
        """No-op: SonarLint Core unavailable in Python port; shutdown is a no-op."""
        logger.info("SonarLint Core unavailable in Python port; shutdown is a no-op")

    # ------------------------------------------------------------------ #
    # Telemetry / notify — no-ops                                          #
    # ------------------------------------------------------------------ #

    def notify_transport_mode_used(self) -> None:
        """No-op: SonarLint Core unavailable in Python port; notify_transport_mode_used is a no-op."""
        logger.info(
            "SonarLint Core unavailable in Python port; notify_transport_mode_used is a no-op"
        )

    def notify_sonarqube_ide_integration(self) -> None:
        """No-op: SonarLint Core unavailable in Python port; notify_sonarqube_ide_integration is a no-op."""
        logger.info(
            "SonarLint Core unavailable in Python port; notify_sonarqube_ide_integration is a no-op"
        )

    def notify_tool_called(self, tool_name: str, succeeded: bool) -> None:
        """No-op: SonarLint Core unavailable in Python port; notify_tool_called is a no-op."""
        logger.info(
            "SonarLint Core unavailable in Python port; notify_tool_called is a no-op"
        )

    # ------------------------------------------------------------------ #
    # File-system / configuration scope — raise SonarLintUnavailableError  #
    # ------------------------------------------------------------------ #

    async def analyze_files_and_track(
        self,
        analysis_id: str,
        files_to_analyze: list[str],
    ) -> Any:
        """Raise SonarLintUnavailableError — analyzer is Java-only."""
        raise SonarLintUnavailableError()

    def did_add_configuration_scopes(self, scopes: Any) -> None:
        """Raise SonarLintUnavailableError — analyzer is Java-only."""
        raise SonarLintUnavailableError()

    def did_update_file_system(
        self,
        added: list[Any] | None = None,
        changed: list[Any] | None = None,
        removed: list[Any] | None = None,
    ) -> None:
        """Raise SonarLintUnavailableError — analyzer is Java-only."""
        raise SonarLintUnavailableError()

    def add_file(self, client_file_dto: Any) -> None:
        """Raise SonarLintUnavailableError — analyzer is Java-only."""
        raise SonarLintUnavailableError()

    def remove_file(self, file: Any) -> None:
        """Raise SonarLintUnavailableError — analyzer is Java-only."""
        raise SonarLintUnavailableError()

    def update_standalone_rules_configuration(
        self, rule_configuration_by_key: dict[str, Any]
    ) -> None:
        """Raise SonarLintUnavailableError — analyzer is Java-only."""
        raise SonarLintUnavailableError()

    def update_rules_configuration(
        self, rule_configuration_by_key: dict[str, Any]
    ) -> None:
        """Raise SonarLintUnavailableError — analyzer is Java-only."""
        raise SonarLintUnavailableError()

    def to_client_file_dto(
        self,
        file_path: Path,
        content: str,
        language: str | None,
        is_test: bool,
    ) -> Any:
        """Raise SonarLintUnavailableError — analyzer is Java-only."""
        raise SonarLintUnavailableError()

    def get_work_dir(self) -> Path:
        """Return the default .sonarlint working directory (no SL Core needed)."""
        return Path.home() / ".sonarlint"
