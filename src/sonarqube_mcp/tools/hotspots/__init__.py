# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Security hotspots tool category."""
from sonarqube_mcp.tools.hotspots.change_security_hotspot_status_tool import (
    ChangeSecurityHotspotStatusTool,
)
from sonarqube_mcp.tools.hotspots.search_security_hotspots_tool import SearchSecurityHotspotsTool
from sonarqube_mcp.tools.hotspots.show_security_hotspot_tool import ShowSecurityHotspotTool

__all__ = [
    "ChangeSecurityHotspotStatusTool",
    "SearchSecurityHotspotsTool",
    "ShowSecurityHotspotTool",
]
