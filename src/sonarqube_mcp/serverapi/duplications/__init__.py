# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Duplications serverapi subpackage."""
from sonarqube_mcp.serverapi.duplications.api import DuplicationsApi
from sonarqube_mcp.serverapi.duplications.responses import DuplicationsResponse

__all__ = [
    "DuplicationsApi",
    "DuplicationsResponse",
]
