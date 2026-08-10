# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Duplications tool category."""
from sonarqube_mcp.tools.duplications.get_duplications_tool import GetDuplicationsTool
from sonarqube_mcp.tools.duplications.search_duplicated_files_tool import SearchDuplicatedFilesTool

__all__ = [
    "GetDuplicationsTool",
    "SearchDuplicatedFilesTool",
]
