# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""ManagedStdioClientTransport — port of client/ManagedStdioClientTransport.java.

The Java original manually managed a subprocess + reactive streams for
JSON-RPC over stdin/stdout.  In Python, the ``mcp`` SDK provides
``stdio_client(StdioServerParameters)``, an async context manager that
handles all of that.  This class is a thin lifecycle wrapper so the rest
of the code can call ``start()`` / ``stop()`` / ``get_session_streams()``
without caring about the SDK internals.

Process termination follows the same semantics as the Java class:
  1. Signal the subprocess with SIGTERM (default ``anyio`` behaviour on POSIX).
  2. Wait up to ``PROCESS_TERMINATION_TIMEOUT_SECONDS`` seconds.
  3. Force-kill with SIGKILL if the process did not exit in time.
"""
from __future__ import annotations

from contextlib import AsyncExitStack

import anyio
import structlog
from mcp.client.stdio import StdioServerParameters, stdio_client
from mcp.shared._stream_protocols import ReadStream, WriteStream
from mcp.shared.message import SessionMessage

_LOG = structlog.get_logger(__name__)

PROCESS_TERMINATION_TIMEOUT_SECONDS: float = 5.0


class ManagedStdioClientTransport:
    """Wraps the MCP SDK ``stdio_client`` for explicit lifecycle management.

    Usage::

        transport = ManagedStdioClientTransport("my-server", server_params)
        await transport.start()
        read, write = transport.get_session_streams()
        # ... use streams ...
        await transport.stop()
    """

    def __init__(self, server_name: str, server_params: StdioServerParameters) -> None:
        self._server_name = server_name
        self._server_params = server_params
        self._read_stream: ReadStream[SessionMessage | Exception] | None = None
        self._write_stream: WriteStream[SessionMessage] | None = None
        self._exit_stack: AsyncExitStack | None = None

    async def start(self) -> None:
        """Spawn the subprocess and establish stdio streams."""
        _LOG.info("MCP server starting", server_name=self._server_name)
        exit_stack = AsyncExitStack()
        try:
            read_stream, write_stream = await exit_stack.enter_async_context(
                stdio_client(self._server_params)
            )
        except Exception:
            await exit_stack.aclose()
            raise
        self._exit_stack = exit_stack
        self._read_stream = read_stream
        self._write_stream = write_stream
        _LOG.info("MCP server started", server_name=self._server_name)

    async def stop(self) -> None:
        """Gracefully stop the subprocess, force-killing after timeout."""
        _LOG.debug(
            "Initiating graceful shutdown", server_name=self._server_name
        )
        if self._exit_stack is not None:
            try:
                with anyio.fail_after(PROCESS_TERMINATION_TIMEOUT_SECONDS):
                    await self._exit_stack.aclose()
            except TimeoutError:
                _LOG.warning(
                    "Process did not terminate gracefully within timeout, forcing",
                    server_name=self._server_name,
                    timeout=PROCESS_TERMINATION_TIMEOUT_SECONDS,
                )
                # The SDK's stdio_client uses anyio process management which
                # sends SIGKILL on aclose failure — no extra action needed here.
            except Exception as exc:  # noqa: BLE001
                _LOG.error(
                    "Error during graceful shutdown",
                    server_name=self._server_name,
                    error=str(exc),
                )
            finally:
                self._exit_stack = None
                self._read_stream = None
                self._write_stream = None
        _LOG.debug("Graceful shutdown completed", server_name=self._server_name)

    def get_session_streams(
        self,
    ) -> tuple[ReadStream[SessionMessage | Exception], WriteStream[SessionMessage]]:
        """Return the (read, write) stream pair for ``ClientSession``."""
        if self._read_stream is None or self._write_stream is None:
            raise RuntimeError(
                f"Transport for '{self._server_name}' is not started. "
                "Call start() first."
            )
        return self._read_stream, self._write_stream

    @property
    def server_name(self) -> str:
        return self._server_name
