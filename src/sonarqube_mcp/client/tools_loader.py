# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""ProxiedToolsLoader — port of client/ProxiedToolsLoader.java.

Parses the proxied-mcp-servers config, filters by transport compatibility and
binary availability, spins up an ``McpClientManager``, and wraps each
discovered tool in a ``ProxiedMcpTool``.
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path

import structlog

from sonarqube_mcp.client.config_parser import ProxiedServerConfigParser
from sonarqube_mcp.client.manager import McpClientManager
from sonarqube_mcp.client.proxied_config import ProxiedMcpServerConfig
from sonarqube_mcp.client.transport_mode import TransportMode
from sonarqube_mcp.tools.base import Tool
from sonarqube_mcp.tools.proxied.proxied_mcp_tool import ProxiedMcpTool

_LOG = structlog.get_logger(__name__)


class ProxiedToolsLoader:
    """Loads proxied MCP tools by delegating to ``McpClientManager``."""

    def __init__(self) -> None:
        self._mcp_client_manager: McpClientManager | None = None

    async def load_proxied_tools(
        self,
        current_transport_mode: TransportMode,
        mcp_server_id: str,
    ) -> list[Tool]:
        """Parse config, filter, connect to servers, and return wrapped tools."""
        parse_result = ProxiedServerConfigParser.parse()

        if not parse_result.success:
            _LOG.warning(
                "Failed to load proxied MCP servers configuration",
                error=parse_result.error,
            )
            _LOG.warning("Continuing without proxied MCP servers")
            return []

        all_configs = parse_result.configs
        if not all_configs:
            _LOG.info("No proxied MCP servers configured")
            return []

        compatible_configs: list[ProxiedMcpServerConfig] = []
        for config in all_configs:
            if config.supports_transport(current_transport_mode):
                compatible_configs.append(config)
            else:
                _LOG.info(
                    "Skipping proxied MCP server — transport not supported",
                    server=config.name,
                    current=current_transport_mode.to_config_string(),
                    supports=[t.to_config_string() for t in config.supported_transports],
                )

        if not compatible_configs:
            _LOG.info(
                "No proxied tool providers compatible with current transport",
                current=current_transport_mode.to_config_string(),
                total_configured=len(all_configs),
            )
            return []

        reachable_configs: list[ProxiedMcpServerConfig] = []
        for config in compatible_configs:
            if _is_command_available(config.command):
                reachable_configs.append(config)
            else:
                _LOG.warning(
                    "Binary not found or not executable — skipping proxied server",
                    server=config.name,
                    command=config.command,
                )

        if not reachable_configs:
            _LOG.warning(
                "No proxied server binaries are reachable",
                commands=[c.command for c in compatible_configs],
            )
            return []

        _LOG.info(
            "Initializing proxied MCP servers",
            count=len(reachable_configs),
        )
        try:
            manager = McpClientManager(reachable_configs, mcp_server_id)
            await manager.initialize()
            self._mcp_client_manager = manager

            tools: list[Tool] = []
            for mapping in manager.get_all_proxied_tools().values():
                tools.append(
                    ProxiedMcpTool(
                        server_id=mapping.server_id,
                        original_tool_name=mapping.original_tool_name,
                        mcp_tool_definition=mapping.tool,
                        mcp_client_manager=manager,
                    )
                )

            _LOG.info(
                "Loaded proxied tools",
                tool_count=len(tools),
                connected=manager.get_connected_count(),
                total=manager.get_total_count(),
            )
            return tools
        except Exception as exc:  # noqa: BLE001
            _LOG.error(
                "Failed to initialize proxied MCP servers",
                error=str(exc),
            )
            _LOG.warning("Continuing without proxied MCP servers")
            return []

    def get_proxied_instructions(self) -> list[str]:
        if self._mcp_client_manager is None:
            return []
        return self._mcp_client_manager.get_proxied_instructions()

    async def shutdown(self) -> None:
        if self._mcp_client_manager is not None:
            try:
                await self._mcp_client_manager.shutdown()
            except Exception as exc:  # noqa: BLE001
                _LOG.error(
                    "Error shutting down proxied MCP servers", error=str(exc)
                )

    @staticmethod
    def compose_instructions(
        base_instructions: str, proxied_instructions: list[str]
    ) -> str:
        """Append each proxied server's instructions to the base instructions."""
        if not proxied_instructions:
            return base_instructions
        parts = [base_instructions]
        for instr in proxied_instructions:
            if instr and instr.strip():
                parts.append(instr)
        return "\n\n".join(parts)


def _is_command_available(command: str) -> bool:
    """Return True when *command* is an executable file (absolute path or in PATH)."""
    path = Path(command)
    if path.is_absolute():
        return path.is_file() and os.access(path, os.X_OK)
    resolved = shutil.which(command)
    return resolved is not None


__all__ = ["ProxiedToolsLoader"]
