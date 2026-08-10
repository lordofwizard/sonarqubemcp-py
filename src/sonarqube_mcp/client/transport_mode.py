# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""TransportMode — port of client/TransportMode.java."""
from __future__ import annotations

from enum import StrEnum


class TransportMode(StrEnum):
    """The transport modes supported by a proxied MCP server."""

    STDIO = "stdio"
    HTTP = "http"

    @classmethod
    def from_string(cls, value: str) -> TransportMode:
        """Parse a transport mode string (case-insensitive).

        Raises ``ValueError`` on unknown / blank values.
        """
        if not value or not value.strip():
            raise ValueError("Transport mode cannot be null or blank")
        normalized = value.strip().lower()
        try:
            return cls(normalized)
        except ValueError:
            raise ValueError(
                f"Invalid transport mode: '{value}'. Valid values are: stdio, http"
            ) from None

    def to_config_string(self) -> str:
        """Return the lowercase config-file representation."""
        return self.value
