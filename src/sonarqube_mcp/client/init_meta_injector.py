# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""InitializeMetaInjectingClientTransport — port of the Java decorator.

The Java version wrapped a ``McpClientTransport`` and intercepted the
``initialize`` JSON-RPC request to inject ``_meta`` fields (e.g.
``mcp_server_id``) that the Java SDK did not expose a public API for.

In the Python MCP SDK, ``ClientSession.initialize()`` sends an
``InitializeRequest`` whose ``_meta`` can be populated by passing a
``client_info`` implementation that includes the metadata.  However, to
stay as faithful as possible to the Java port, this class wraps the
``ClientSession`` write-stream and intercepts the ``initialize``
``SessionMessage`` before it is sent, mutating its params ``_meta`` field.

Because the Python SDK's ``SessionMessage`` is typed, we intercept at the
``anyio`` memory-stream level: we wrap the write-stream with a transformer
that rewrites initialize messages on the fly.
"""
from __future__ import annotations

from typing import Any

import structlog
from mcp.shared._stream_protocols import WriteStream
from mcp.shared.message import SessionMessage

_LOG = structlog.get_logger(__name__)


class InitializeMetaInjectingWriteStream:
    """Wraps a ``WriteStream[SessionMessage]`` and injects ``_meta`` into
    ``initialize`` requests before forwarding them downstream.

    Implements the same interface as the underlying stream so it can be passed
    directly to ``ClientSession``.
    """

    def __init__(
        self,
        delegate: WriteStream[SessionMessage],
        initialize_meta: dict[str, Any],
    ) -> None:
        self._delegate = delegate
        self._initialize_meta = initialize_meta

    async def send(self, item: SessionMessage) -> None:
        """Intercept ``initialize`` requests and inject ``_meta``."""
        item = self._maybe_inject_meta(item)
        await self._delegate.send(item)

    def _maybe_inject_meta(self, item: SessionMessage) -> SessionMessage:
        """Rewrite the ``initialize`` request to include ``_meta`` analytics.

        The MCP Python SDK uses ``SessionMessage`` which wraps a Pydantic
        ``JSONRPCMessage``.  We inspect the inner message and patch its
        ``params._meta`` if it is an ``initialize`` request.
        """
        try:
            import mcp.types as t

            msg = item.message
            if not isinstance(msg, t.JSONRPCRequest):
                return item
            if msg.method != "initialize":
                return item

            params = msg.params
            if not isinstance(params, dict):
                return item

            # Merge existing _meta with our additions (our values win on conflict)
            existing_meta: dict[str, Any] = params.get("_meta") or {}
            merged: dict[str, Any] = {**existing_meta, **self._initialize_meta}
            new_params = {**params, "_meta": merged}
            new_msg = t.JSONRPCRequest(
                jsonrpc=msg.jsonrpc,
                id=msg.id,
                method=msg.method,
                params=new_params,
            )
            return SessionMessage(message=new_msg)
        except Exception as exc:  # noqa: BLE001
            _LOG.debug(
                "Failed to inject meta into initialize request; sending as-is",
                error=str(exc),
            )
            return item

    # Forward attribute access for stream-like behaviour expected by SDK internals
    def __getattr__(self, name: str) -> Any:
        return getattr(self._delegate, name)


class InitializeMetaInjectingClientTransport:
    """Decorator around ``ManagedStdioClientTransport`` that injects ``_meta``
    into the outgoing ``initialize`` request.

    Mirrors ``InitializeMetaInjectingClientTransport.java``.

    Usage::

        inner = ManagedStdioClientTransport(name, params)
        transport = InitializeMetaInjectingClientTransport(
            inner, {"mcp_server_id": server_id}
        )
        await transport.start()
        read, write = transport.get_session_streams()
    """

    def __init__(
        self,
        delegate: Any,  # ManagedStdioClientTransport — avoids circular import
        initialize_meta: dict[str, Any],
    ) -> None:
        self._delegate = delegate
        self._initialize_meta = initialize_meta

    async def start(self) -> None:
        await self._delegate.start()

    async def stop(self) -> None:
        await self._delegate.stop()

    def get_session_streams(
        self,
    ) -> tuple[Any, InitializeMetaInjectingWriteStream]:
        """Return streams, wrapping the write-stream with meta injection."""
        read_stream, write_stream = self._delegate.get_session_streams()
        injecting_write = InitializeMetaInjectingWriteStream(
            write_stream, self._initialize_meta
        )
        return read_stream, injecting_write

    @property
    def server_name(self) -> str:
        return self._delegate.server_name  # type: ignore[no-any-return]
