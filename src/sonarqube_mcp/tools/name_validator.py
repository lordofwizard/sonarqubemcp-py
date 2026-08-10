# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Validates tool names according to MCP SEP-986 specification.

See: https://modelcontextprotocol.io/community/seps/986-specify-format-for-tool-names
"""
from __future__ import annotations

import re

_MAX_LENGTH: int = 64
_VALID_TOOL_NAME_PATTERN: re.Pattern[str] = re.compile(r"^[a-zA-Z0-9_\-./]+$")


def validate(tool_name: str) -> None:
    """Validate a tool name according to MCP SEP-986.

    Raises ``ValueError`` when the name is empty, exceeds 64 characters, or
    contains characters outside ``[a-zA-Z0-9_-./ ]``.
    """
    if not tool_name:
        raise ValueError("Tool name cannot be null or empty")

    if len(tool_name) > _MAX_LENGTH:
        raise ValueError(
            f"Tool name must be {_MAX_LENGTH} characters maximum. "
            f"Found: '{tool_name}' ({len(tool_name)} characters)"
        )

    if not _VALID_TOOL_NAME_PATTERN.match(tool_name):
        raise ValueError(
            "Tool name contains invalid characters. Only alphanumeric characters, underscores (_), "
            f"dashes (-), dots (.), and forward slashes (/) are allowed. Found: '{tool_name}'"
        )
