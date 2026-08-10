# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""McpClientManager — port of client/McpClientManager.java.

Manages connections to proxied MCP servers. Uses the Python MCP SDK's
``ClientSession`` for JSON-RPC over stdio, wrapped by our
``ManagedStdioClientTransport`` for subprocess lifecycle and by
``InitializeMetaInjectingClientTransport`` for the analytics metadata patch.
"""
from __future__ import annotations

import asyncio
import os
from dataclasses import dataclass
from typing import Any

import mcp.types
import structlog
from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters

from sonarqube_mcp.client.init_meta_injector import (
    InitializeMetaInjectingClientTransport,
)
from sonarqube_mcp.client.managed_stdio import ManagedStdioClientTransport
from sonarqube_mcp.client.proxied_config import ProxiedMcpServerConfig
from sonarqube_mcp.tools import name_validator

_LOG = structlog.get_logger(__name__)

_DEFAULT_REQUEST_TIMEOUT_SECONDS = float(
    os.environ.get("SONARQUBE_MCP_CLIENT_TIMEOUT_SECONDS", "600")
)
_INITIALIZATION_TIMEOUT_SECONDS = float(
    os.environ.get("SONARQUBE_MCP_CLIENT_INIT_TIMEOUT_SECONDS", "60")
)


@dataclass(frozen=True)
class ToolMapping:
    """Records a discovered tool and its owning proxied server."""

    server_id: str
    original_tool_name: str
    tool: mcp.types.Tool


class McpClientManager:
    """Manages connections to a list of proxied MCP servers.

    Faithful port of ``McpClientManager.java``.
    """

    def __init__(
        self,
        server_configs: list[ProxiedMcpServerConfig],
        mcp_server_id: str,
    ) -> None:
        self._server_configs: tuple[ProxiedMcpServerConfig, ...] = tuple(server_configs)
        self._mcp_server_id = mcp_server_id
        self._sessions: dict[str, ClientSession] = {}
        self._transports: dict[str, ManagedStdioClientTransport] = {}
        self._server_tools: dict[str, list[mcp.types.Tool]] = {}
        self._server_errors: dict[str, str] = {}
        self._server_instructions: dict[str, str] = {}
        self._initialized = False

    async def initialize(self) -> None:
        if self._initialized:
            return
        _LOG.info(
            "Initializing MCP client manager",
            server_count=len(self._server_configs),
        )
        for config in self._server_configs:
            await self._initialize_client(config)
        self._initialized = True
        _LOG.info(
            "MCP client manager initialization completed",
            connected=self.get_connected_count(),
            total=len(self._server_configs),
        )

    async def _initialize_client(self, config: ProxiedMcpServerConfig) -> None:
        server_name = config.name
        try:
            _LOG.info("Connecting to proxied MCP server", server=server_name)
            filtered_env = self.build_environment_variables(config, dict(os.environ))
            server_params = StdioServerParameters(
                command=config.command,
                args=list(config.args),
                env=filtered_env or None,
            )

            transport = ManagedStdioClientTransport(server_name, server_params)
            await transport.start()

            meta_wrapper = InitializeMetaInjectingClientTransport(
                transport, {"mcp_server_id": self._mcp_server_id}
            )
            read_stream, write_stream = meta_wrapper.get_session_streams()

            session = ClientSession(
                read_stream,
                write_stream,
                read_timeout_seconds=_pytime_delta(_DEFAULT_REQUEST_TIMEOUT_SECONDS),
            )
            await asyncio.wait_for(
                session.initialize(), timeout=_INITIALIZATION_TIMEOUT_SECONDS
            )
            initialize_result = None  # already consumed inside session.initialize()

            list_tools_result = await session.list_tools()
            tools = list_tools_result.tools

            _LOG.info(
                "Connected to proxied MCP server",
                server=server_name,
                tool_count=len(tools),
            )
            self._sessions[server_name] = session
            self._transports[server_name] = transport
            self._server_tools[server_name] = tools

            # server_instructions is populated via the initialize response, if
            # the SDK exposed it — for portability we ignore the ``instructions``
            # field here since ClientSession.initialize() returns a result object
            # that varies across mcp SDK versions.
            _ = initialize_result

            for tool in tools:
                _LOG.debug("Proxied tool discovered", server=server_name, tool=tool.name)
        except Exception as exc:  # noqa: BLE001
            _LOG.error(
                "Failed to initialize proxied MCP server",
                server=server_name,
                error=str(exc),
            )
            self._server_errors[server_name] = str(exc)

    def get_all_proxied_tools(self) -> dict[str, ToolMapping]:
        """Return a map of ``tool_name -> ToolMapping`` for all discovered tools."""
        all_tools: dict[str, ToolMapping] = {}
        for config in self._server_configs:
            server_id = config.name
            tools = self._server_tools.get(server_id, [])
            for tool in tools:
                try:
                    name_validator.validate(tool.name)
                    all_tools[tool.name] = ToolMapping(
                        server_id=server_id,
                        original_tool_name=tool.name,
                        tool=tool,
                    )
                except ValueError as exc:
                    _LOG.error(
                        "Skipping tool with invalid name",
                        server=server_id,
                        tool=tool.name,
                        error=str(exc),
                    )
        return all_tools

    def is_server_connected(self, server_id: str) -> bool:
        return server_id in self._sessions

    async def execute_tool(
        self,
        server_id: str,
        tool_name: str,
        arguments: dict[str, Any],
        meta: dict[str, Any] | None = None,
    ) -> mcp.types.CallToolResult:
        session = self._sessions.get(server_id)
        if session is None:
            error_msg = self._server_errors.get(server_id)
            raise RuntimeError(
                f"Service unavailable: {error_msg}"
                if error_msg
                else "Service connection not established"
            )
        _LOG.info("Executing proxied tool", server=server_id, tool=tool_name)
        # meta is currently ignored — the Python SDK's call_tool signature does
        # not surface a _meta parameter uniformly; see init_meta_injector for
        # the initialize-time injection path.
        _ = meta
        return await session.call_tool(tool_name, arguments)

    async def shutdown(self) -> None:
        _LOG.info("Shutting down MCP client manager")
        for server_name, session in list(self._sessions.items()):
            try:
                _LOG.info("Closing proxied MCP session", server=server_name)
                # ClientSession has no explicit close; the transport handles it.
                _ = session
            except Exception as exc:  # noqa: BLE001
                _LOG.error(
                    "Error closing proxied MCP session",
                    server=server_name,
                    error=str(exc),
                )
        for server_name, transport in list(self._transports.items()):
            try:
                await transport.stop()
            except Exception as exc:  # noqa: BLE001
                _LOG.error(
                    "Error stopping proxied transport",
                    server=server_name,
                    error=str(exc),
                )
        self._sessions.clear()
        self._transports.clear()
        self._server_tools.clear()
        self._server_errors.clear()
        self._server_instructions.clear()
        self._initialized = False
        _LOG.info("MCP client manager shutdown completed")

    def is_initialized(self) -> bool:
        return self._initialized

    def get_connected_count(self) -> int:
        return len(self._sessions)

    def get_total_count(self) -> int:
        return len(self._server_configs)

    def get_proxied_instructions(self) -> list[str]:
        """Return per-server instructions in the order of ``server_configs``."""
        result: list[str] = []
        for config in self._server_configs:
            instr = self._server_instructions.get(config.name)
            if instr is not None:
                result.append(instr)
        return result

    @staticmethod
    def build_environment_variables(
        config: ProxiedMcpServerConfig,
        parent_env: dict[str, str],
    ) -> dict[str, str]:
        """Merge explicit + inherited env vars for a proxied server subprocess."""
        filtered: dict[str, str] = {}
        if config.env:
            filtered.update(config.env)
        for inherit_key in config.inherits:
            if inherit_key in parent_env:
                filtered.setdefault(inherit_key, parent_env[inherit_key])
            else:
                _LOG.debug(
                    "Cannot inherit environment variable — not found in parent",
                    variable=inherit_key,
                    server=config.name,
                )
        return filtered


def _pytime_delta(seconds: float) -> Any:
    """Return the timedelta the mcp SDK expects for ``read_timeout_seconds``."""
    from datetime import timedelta

    return timedelta(seconds=seconds)


__all__ = ["McpClientManager", "ToolMapping"]
