# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""In-process MCP test harness.

Mirrors the Java ``SonarQubeMcpServerTestHarness`` / ``InMemoryClientTransport``
pattern: wires an MCP server and an MCP client over in-memory byte streams
provided by the official Python MCP SDK's ``create_client_server_memory_streams``
helper so tests never hit the network.

Usage::

    async with McpTestClient(mcp_server) as client:
        tools = await client.list_tools()
        result = await client.call_tool("my_tool", {"arg": "value"})
"""
from __future__ import annotations

import asyncio
import contextlib
from types import TracebackType
from typing import Any, Self

import anyio
from mcp import ClientSession
from mcp.server import InitializationOptions, NotificationOptions, Server
from mcp.shared.memory import create_client_server_memory_streams
from mcp.types import CallToolResult, ListToolsResult

MCP_CLIENT_TIMEOUT_SECONDS: float = 5.0


class McpTestClient:
    """Async context manager that connects an MCP client to an MCP server in-process."""

    def __init__(self, server: Server[Any]) -> None:
        self._server = server
        self._session: ClientSession | None = None
        self._task_group: anyio.abc.TaskGroup | None = None
        self._tg_cm: Any = None

    async def __aenter__(self) -> Self:
        self._tg_cm = anyio.create_task_group()
        self._task_group = await self._tg_cm.__aenter__()
        tg = self._task_group

        init_options: InitializationOptions = self._server.create_initialization_options(
            notification_options=NotificationOptions(),
        )

        # We can't use the async context manager form of create_client_server_memory_streams
        # directly inside an __aenter__, so we use a more manual approach.
        # Use a started event to signal when the client session is ready.
        self._ready_event: asyncio.Event = asyncio.Event()
        self._session_holder: list[ClientSession] = []

        async def _run_pair() -> None:
            async with create_client_server_memory_streams() as (client_streams, server_streams):
                client_read, client_write = client_streams
                server_read, server_write = server_streams

                async with ClientSession(
                    read_stream=client_read,
                    write_stream=client_write,
                    read_timeout_seconds=MCP_CLIENT_TIMEOUT_SECONDS,
                ) as session:
                    self._session_holder.append(session)
                    self._ready_event.set()

                    # Run server concurrently
                    async with anyio.create_task_group() as inner_tg:
                        inner_tg.start_soon(
                            self._server.run,
                            server_read,
                            server_write,
                            init_options,
                        )
                        await session.initialize()
                        # Park here until cancelled (outer task group cancelled on __aexit__)
                        await asyncio.get_event_loop().create_future()

        tg.start_soon(_run_pair)
        # Wait until the session is ready
        await asyncio.wait_for(self._ready_event.wait(), timeout=MCP_CLIENT_TIMEOUT_SECONDS)
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if self._tg_cm is not None and self._task_group is not None:
            self._task_group.cancel_scope.cancel()
            with contextlib.suppress(Exception):
                await self._tg_cm.__aexit__(exc_type, exc_val, exc_tb)

    @property
    def _session_checked(self) -> ClientSession:
        if not self._session_holder:
            raise RuntimeError("McpTestClient session not yet ready; use 'async with McpTestClient(...) as client'")
        return self._session_holder[0]

    async def list_tools(self) -> ListToolsResult:
        """Return the server's tool list."""
        return await asyncio.wait_for(
            self._session_checked.list_tools(),
            timeout=MCP_CLIENT_TIMEOUT_SECONDS,
        )

    async def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> CallToolResult:
        """Call a named tool and return the result."""
        return await asyncio.wait_for(
            self._session_checked.call_tool(name, arguments or {}),
            timeout=MCP_CLIENT_TIMEOUT_SECONDS,
        )


__all__ = ["MCP_CLIENT_TIMEOUT_SECONDS", "McpTestClient"]
