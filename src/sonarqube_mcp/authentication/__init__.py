# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Authentication package — auth mode enum and HTTP auth filter."""
from __future__ import annotations

from sonarqube_mcp.authentication.auth_filter import (
    extract_token,
    make_auth_dependency,
    require_transport_context,
)
from sonarqube_mcp.authentication.auth_mode import AuthMode

__all__ = [
    "AuthMode",
    "extract_token",
    "make_auth_dependency",
    "require_transport_context",
]
