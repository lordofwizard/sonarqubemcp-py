# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""TransportContext — per-request context carrying auth token, org, toolsets, and read-only flag.

Mirrors the values stored in Java's McpTransportContext via the context-extractor
in HttpServerTransportProvider (keys: sonarqube-token, sonarqube-org,
sonarqube-toolsets, sonarqube-read-only).
"""
from __future__ import annotations

from dataclasses import dataclass, field

from sonarqube_mcp.tools.base import ToolCategory


@dataclass
class TransportContext:
    """Per-request context populated by the authentication filter."""

    token: str = ""
    """Bearer token extracted from Authorization header (empty string when absent)."""

    org: str | None = None
    """SonarQube Cloud organisation key from SONARQUBE_ORG header (or server-level default)."""

    toolsets: set[ToolCategory] = field(default_factory=ToolCategory.default_enabled)
    """Allowed tool categories for this request; defaults to the server-wide enabled set."""

    read_only: bool = False
    """When True, only read-only tools may be invoked."""

    @classmethod
    def empty(cls) -> TransportContext:
        """Return an empty context (stdio / no per-request filtering)."""
        return cls(token="", org=None, toolsets=ToolCategory.default_enabled(), read_only=False)


__all__ = ["TransportContext"]
