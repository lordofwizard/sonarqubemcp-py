# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
from __future__ import annotations

import enum


class AuthMode(enum.StrEnum):
    """Authentication mode for the MCP HTTP server.

    Note: Authentication is only used in HTTP mode.  Stdio mode has no HTTP
    authentication.
    """

    TOKEN = "TOKEN"
    OAUTH = "OAUTH"

    @classmethod
    def from_string(cls, value: str | None) -> AuthMode:
        """Parse authentication mode from string (case-insensitive).

        Defaults to TOKEN when *value* is ``None`` or blank.
        Raises ``ValueError`` for unrecognised values.
        """
        if not value or not value.strip():
            return cls.TOKEN
        try:
            return cls[value.upper()]
        except KeyError as exc:
            raise ValueError(
                f"Invalid authentication mode: {value}. Valid values are: TOKEN, OAUTH"
            ) from exc
