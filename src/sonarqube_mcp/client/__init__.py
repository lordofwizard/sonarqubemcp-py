# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Proxied MCP client subpackage."""
from sonarqube_mcp.client.config_parser import ProxiedServerConfigParser
from sonarqube_mcp.client.init_meta_injector import (
    InitializeMetaInjectingClientTransport,
)
from sonarqube_mcp.client.managed_stdio import ManagedStdioClientTransport
from sonarqube_mcp.client.manager import McpClientManager, ToolMapping
from sonarqube_mcp.client.proxied_config import ProxiedMcpServerConfig
from sonarqube_mcp.client.tools_loader import ProxiedToolsLoader
from sonarqube_mcp.client.transport_mode import TransportMode

__all__ = [
    "InitializeMetaInjectingClientTransport",
    "ManagedStdioClientTransport",
    "McpClientManager",
    "ProxiedMcpServerConfig",
    "ProxiedServerConfigParser",
    "ProxiedToolsLoader",
    "ToolMapping",
    "TransportMode",
]
