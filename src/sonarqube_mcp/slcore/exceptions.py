# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""SonarLint Core stub exceptions.

Raised by any code path that requires SonarLint Core (Java-only),
which is unavailable in the Python port.
"""
from __future__ import annotations

_UNAVAILABLE_MESSAGE = (
    "Local SonarLint Core analysis is not available in this Python port of the SonarQube MCP server. "
    "Use the upstream Java version (docker.io/sonarsource/sonarqube-mcp-server) "
    "or run a SonarQube scanner separately."
)


class SonarLintUnavailableError(RuntimeError):
    """Raised when a code path requires SonarLint Core, which is Java-only.

    This error is raised instead of actually performing local analysis,
    and the corresponding tools return ``Tool.Result.failure(...)`` with
    the same message so callers receive a clear, actionable error.
    """

    def __init__(self, message: str = _UNAVAILABLE_MESSAGE) -> None:
        super().__init__(message)


__all__ = ["_UNAVAILABLE_MESSAGE", "SonarLintUnavailableError"]
