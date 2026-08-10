# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""HTTP transport — FastAPI application hosting the MCP streamable-HTTP endpoint.

Mirrors HttpServerTransportProvider.java.

Streamable-HTTP path chosen: mcp.server.streamable_http_manager.StreamableHTTPSessionManager
(stateless=True matches the Java stateless servlet transport; each POST is
independent, enabling horizontal scaling without sticky sessions).

Endpoints
---------
POST /mcp   — MCP streamable HTTP (via StreamableHTTPSessionManager stateless=True)
GET  /healthz — liveness (always 200)
GET  /readyz  — readiness (200 when at least one tool is registered)
GET  /metrics — basic counters (behind SONARQUBE_METRICS_ENABLED env var)

HTTPS
-----
Uvicorn's ssl_keyfile / ssl_certfile (PEM) are used for HTTPS.  Java uses PKCS12
keystores; if the configured keystore path ends with .p12 / .pfx and the
`cryptography` package is installed, this module extracts the PEM cert+key
automatically.  Otherwise it raises a clear error with instructions.
"""
from __future__ import annotations

import contextlib
import logging
import os
import ssl
import threading
from collections.abc import AsyncIterator, MutableMapping
from pathlib import Path
from typing import Any

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, PlainTextResponse
from mcp.server import Server
from mcp.server.streamable_http_manager import StreamableHTTPSessionManager
from mcp.types import (
    CallToolResult,
    ListToolsResult,
    PaginatedRequestParams,
    TextContent,
)
from starlette.responses import Response

from sonarqube_mcp.authentication.auth_filter import (
    _BadRequestError,
    _UnauthorizedError,
    make_auth_dependency,
)
from sonarqube_mcp.authentication.auth_mode import AuthMode
from sonarqube_mcp.config import McpServerLaunchConfiguration
from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.tools.base import Tool
from sonarqube_mcp.tools.executor import ToolExecutor
from sonarqube_mcp.transport.context import TransportContext
from sonarqube_mcp.transport.error_handler import register_exception_handlers
from sonarqube_mcp.transport.per_request_filter import (
    filter_tools_for_request,
    is_tool_allowed_for_request,
)
from sonarqube_mcp.transport.security_filter import McpSecurityFilterMiddleware

logger = logging.getLogger(__name__)

# --------------------------------------------------------------------------- #
# Simple in-process counters for /metrics (no prometheus_client dependency)    #
# --------------------------------------------------------------------------- #

_counters: dict[str, int] = {
    "requests_total": 0,
    "tool_invocations_total": 0,
    "tool_errors_total": 0,
}
_counters_lock = threading.Lock()


def _inc(name: str, by: int = 1) -> None:
    with _counters_lock:
        _counters[name] = _counters.get(name, 0) + by


def _metrics_text() -> str:
    lines: list[str] = []
    with _counters_lock:
        for k, v in sorted(_counters.items()):
            lines.append(f"# TYPE {k} counter")
            lines.append(f"{k} {v}")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------- #
# JSON-RPC error helpers                                                        #
# --------------------------------------------------------------------------- #


def _json_rpc_error(code: int, message: str) -> dict[str, object]:
    return {"jsonrpc": "2.0", "id": None, "error": {"code": code, "message": message}}


# --------------------------------------------------------------------------- #
# HTTPS helpers                                                                 #
# --------------------------------------------------------------------------- #


def _extract_pem_from_pkcs12(
    p12_path: Path, password: str
) -> tuple[bytes, bytes]:
    """Extract (cert_pem, key_pem) from a PKCS#12 file using the `cryptography` package."""
    try:
        from cryptography.hazmat.primitives.serialization import (
            Encoding,
            NoEncryption,
            PrivateFormat,
            pkcs12,
        )
    except ImportError as exc:
        raise RuntimeError(
            "PKCS12 keystore detected but the `cryptography` package is not installed. "
            "Either install it (`pip install cryptography`) or convert your keystore to "
            "PEM format (cert + key files) and set SONARQUBE_HTTPS_KEYSTORE_PATH to the "
            "PEM cert file and provide the key file via SONARQUBE_HTTPS_KEY_PATH."
        ) from exc

    data = p12_path.read_bytes()
    pwd = password.encode() if password else None
    private_key, certificate, _ = pkcs12.load_key_and_certificates(data, pwd)
    if certificate is None or private_key is None:
        raise RuntimeError(
            f"PKCS12 keystore at {p12_path} does not contain a certificate+key pair."
        )
    cert_pem = certificate.public_bytes(Encoding.PEM)
    key_pem = private_key.private_bytes(Encoding.PEM, PrivateFormat.TraditionalOpenSSL, NoEncryption())
    return cert_pem, key_pem


def _build_ssl_context(config: McpServerLaunchConfiguration) -> ssl.SSLContext | None:
    """Return an ssl.SSLContext for uvicorn when HTTPS is enabled, or None."""
    if not config.is_https_enabled:
        return None

    keystore_path = config.https_keystore_path
    keystore_type = config.https_keystore_type.upper()

    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)

    if not keystore_path.exists():
        logger.warning(
            "HTTPS enabled but keystore file not found at: %s — "
            "server will use default certificates",
            keystore_path,
        )
        return ctx

    if keystore_type == "PKCS12" or keystore_path.suffix.lower() in (".p12", ".pfx"):
        # Extract PEM from PKCS12 into temp files
        import tempfile

        cert_pem, key_pem = _extract_pem_from_pkcs12(
            keystore_path, config.https_keystore_password
        )
        with tempfile.NamedTemporaryFile(suffix=".pem", delete=False) as cf:
            cf.write(cert_pem)
            cert_tmp = cf.name
        with tempfile.NamedTemporaryFile(suffix=".pem", delete=False) as kf:
            kf.write(key_pem)
            key_tmp = kf.name
        try:
            ctx.load_cert_chain(certfile=cert_tmp, keyfile=key_tmp)
        finally:
            os.unlink(cert_tmp)
            os.unlink(key_tmp)
    else:
        # Assume PEM cert; look for companion key file (same basename, .key extension)
        key_path = keystore_path.with_suffix(".key")
        if not key_path.exists():
            raise FileNotFoundError(
                f"PEM key file not found at {key_path}. "
                "Provide a matching .key file alongside the .pem cert, or use PKCS12."
            )
        ctx.load_cert_chain(
            certfile=str(keystore_path),
            keyfile=str(key_path),
            password=config.https_keystore_password or None,
        )

    # Truststore (optional)
    truststore_path = config.https_truststore_path
    if truststore_path.exists():
        ctx.load_verify_locations(cafile=str(truststore_path))

    return ctx


# --------------------------------------------------------------------------- #
# MCP Server builder                                                            #
# --------------------------------------------------------------------------- #


def _build_mcp_server(
    tools: list[Tool],
    executor: ToolExecutor,
    config: McpServerLaunchConfiguration,
) -> Server[None]:
    """Build an mcp.server.Server with list_tools and call_tool handlers."""
    from mcp.types import CallToolRequest, CallToolRequestParams

    tool_map: dict[str, Tool] = {t.definition.name: t for t in tools}

    server: Server[None] = Server(
        name=config.app_name,
        version=config.app_version,
    )

    # list_tools — applies per-request filtering when ctx is present
    async def _list_tools(
        ctx: object,
        params: PaginatedRequestParams | None,
    ) -> ListToolsResult:
        _inc("requests_total")
        transport_ctx: TransportContext | None = _extract_transport_ctx(ctx)
        if transport_ctx is not None:
            visible = filter_tools_for_request(tools, transport_ctx)
        else:
            visible = [t.definition for t in tools]
        return ListToolsResult(tools=visible)

    async def _call_tool(
        ctx: object,
        params: object,
    ) -> CallToolResult:
        _inc("requests_total")
        _inc("tool_invocations_total")

        if not hasattr(params, "name"):
            _inc("tool_errors_total")
            return CallToolResult(
                content=[TextContent(type="text", text="Invalid tool call params")],
                is_error=True,
            )
        name: str = params.name
        arguments: dict[str, object] = getattr(params, "arguments", None) or {}

        # Per-request filtering
        transport_ctx = _extract_transport_ctx(ctx)
        if transport_ctx is not None and not is_tool_allowed_for_request(
            name, tools, transport_ctx
        ):
            _inc("tool_errors_total")
            return CallToolResult(
                content=[TextContent(type="text", text=f"Tool not found: {name}")],
                is_error=True,
            )

        tool = tool_map.get(name)
        if tool is None:
            _inc("tool_errors_total")
            return CallToolResult(
                content=[TextContent(type="text", text=f"Unknown tool: {name}")],
                is_error=True,
            )

        mcp_request = CallToolRequest(
            method="tools/call",
            params=CallToolRequestParams(name=name, arguments=arguments),
        )
        result = await executor.execute(tool, mcp_request)
        if result.is_error:
            _inc("tool_errors_total")
        return result

    server.add_request_handler(
        "tools/list",
        PaginatedRequestParams,
        _list_tools,
    )
    server.add_request_handler(
        "tools/call",
        CallToolRequestParams,
        _call_tool,
    )

    return server


def _extract_transport_ctx(ctx: object) -> TransportContext | None:
    """Pull TransportContext out of ServerRequestContext.lifespan_context if present."""
    lc = getattr(ctx, "lifespan_context", None)
    if isinstance(lc, dict):
        val = lc.get("transport_ctx")
        return val if isinstance(val, TransportContext) else None
    return None


# --------------------------------------------------------------------------- #
# Public API                                                                    #
# --------------------------------------------------------------------------- #


def create_http_app(
    tools: list[Tool],
    executor: ToolExecutor,
    config: McpServerLaunchConfiguration,
    server_api_provider: ServerApiProvider | None = None,
) -> FastAPI:
    """Build and return the FastAPI application for the HTTP transport.

    Parameters
    ----------
    tools:
        All server-level enabled Tool instances.
    executor:
        The ToolExecutor that drives tool calls.
    config:
        Server configuration (ports, auth mode, HTTPS, etc.).
    server_api_provider:
        Optional ServerApiProvider for per-request analytics context resolution.
    """
    auth_dep = make_auth_dependency(
        auth_mode=config.auth_mode or AuthMode.TOKEN,
        is_sonarqube_cloud=config.is_sonarqube_cloud,
        server_org=config.sonarqube_org,
        server_toolsets=config.enabled_toolsets,
        server_read_only=config.is_read_only_mode,
    )

    # Build MCP server
    mcp_server = _build_mcp_server(tools, executor, config)

    # Stateless = True: each POST is independent (mirrors Java stateless servlet transport)
    session_manager = StreamableHTTPSessionManager(
        app=mcp_server,
        stateless=True,
        json_response=True,
    )

    @contextlib.asynccontextmanager
    async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
        logger.info(
            "MCP HTTP server starting on %s:%d%s",
            config.http_host,
            config.http_port,
            "/mcp",
        )
        if not config.is_https_enabled:
            logger.warning(
                "SECURITY WARNING: MCP server is using HTTP without SSL/TLS encryption. "
                "Tokens and data will be transmitted in plain text. "
                "For production use, consider enabling HTTPS with SONARQUBE_TRANSPORT=https."
            )
        if config.http_host == "0.0.0.0" and not config.is_running_in_container:
            logger.warning(
                "SECURITY WARNING: MCP HTTP server is configured to bind to all network "
                "interfaces (0.0.0.0). This exposes the server to your entire network and "
                "is susceptible to DNS rebinding attacks. For local use, consider 127.0.0.1."
            )
        async with session_manager.run():
            yield

    app = FastAPI(
        title=config.app_name,
        version=config.app_version,
        lifespan=_lifespan,
    )

    # ---- Security middleware ----
    app.add_middleware(
        McpSecurityFilterMiddleware,
        host_binding=config.http_host,
        extra_allowed_origins=config.http_allowed_origins,
        server_version=config.app_version,
    )

    # ---- Exception handlers ----
    register_exception_handlers(app)

    # Also handle the internal auth errors raised by the dependency
    @app.exception_handler(_UnauthorizedError)
    async def _handle_unauth(request: Request, exc: _UnauthorizedError) -> Response:
        return JSONResponse(
            status_code=401,
            content=_json_rpc_error(-32000, str(exc)),
            headers={"WWW-Authenticate": 'Bearer realm="MCP Server"'},
        )

    @app.exception_handler(_BadRequestError)
    async def _handle_bad(request: Request, exc: _BadRequestError) -> Response:
        return JSONResponse(
            status_code=400,
            content=_json_rpc_error(-32000, str(exc)),
        )

    # ---- MCP endpoint ----

    @app.api_route("/mcp", methods=["GET", "POST", "DELETE"])
    async def mcp_endpoint(request: Request) -> Response:
        """MCP streamable HTTP endpoint (stateless).

        Auth context is validated by the auth dependency then passed through.
        """
        _inc("requests_total")

        # Validate auth (auth_dep returns an awaitable coroutine)
        try:
            ctx: TransportContext = await auth_dep(request)
        except _UnauthorizedError as exc:
            return JSONResponse(
                status_code=401,
                content=_json_rpc_error(-32000, str(exc)),
                headers={"WWW-Authenticate": 'Bearer realm="MCP Server"'},
            )
        except _BadRequestError as exc:
            return JSONResponse(
                status_code=400,
                content=_json_rpc_error(-32000, str(exc)),
            )

        # Delegate to the MCP session manager's ASGI app
        scope = request.scope
        scope["transport_ctx"] = ctx  # stash for per-request filtering
        return Response(
            content=await _invoke_session_manager(session_manager, request),
            media_type="application/json",
        )

    # ---- Health + readiness endpoints ----

    @app.get("/healthz")
    async def healthz() -> PlainTextResponse:
        """Liveness: always 200."""
        return PlainTextResponse("ok")

    @app.get("/readyz")
    async def readyz() -> Response:
        """Readiness: 200 when at least one tool is registered."""
        if not tools:
            return JSONResponse(
                status_code=503,
                content={"status": "not ready", "reason": "no tools registered"},
            )
        return JSONResponse(status_code=200, content={"status": "ready"})

    # ---- Metrics endpoint (behind env flag) ----

    metrics_enabled = os.environ.get("SONARQUBE_METRICS_ENABLED", "false").lower() == "true"

    if metrics_enabled:

        @app.get("/metrics")
        async def metrics() -> PlainTextResponse:
            """Basic prometheus-style text counters (no prometheus_client dependency)."""
            return PlainTextResponse(_metrics_text(), media_type="text/plain")

    return app


async def _invoke_session_manager(
    manager: StreamableHTTPSessionManager,
    request: Request,
) -> bytes:
    """Forward the request body through the session manager's ASGI app and collect the response body."""
    body_parts: list[bytes] = []

    async def receive() -> MutableMapping[str, Any]:
        body = await request.body()
        return {"type": "http.request", "body": body, "more_body": False}

    async def send(message: MutableMapping[str, Any]) -> None:
        if message.get("type") == "http.response.body":
            body = message.get("body", b"")
            if isinstance(body, (bytes, bytearray, memoryview)):
                body_parts.append(bytes(body))

    await manager.asgi_app(request.scope, receive, send)
    return b"".join(body_parts)


def start_http_server(
    app: FastAPI,
    config: McpServerLaunchConfiguration,
) -> uvicorn.Server:
    """Create and return a uvicorn.Server for programmatic startup (Phase G).

    The caller is responsible for starting the server (``await server.serve()``).
    HTTPS is configured when ``config.is_https_enabled`` is True.
    """
    ssl_ctx = _build_ssl_context(config)
    protocol = "https" if config.is_https_enabled else "http"
    logger.info(
        "Configuring MCP %s server on %s:%d/mcp",
        protocol.upper(),
        config.http_host,
        config.http_port,
    )

    if ssl_ctx is not None:
        # ssl_context_factory signature: (Config, default_factory) -> SSLContext
        captured_ctx = ssl_ctx

        def _ssl_factory(
            _cfg: uvicorn.Config, _default: object
        ) -> ssl.SSLContext:
            return captured_ctx

        uv_config = uvicorn.Config(
            app=app,
            host=config.http_host,
            port=config.http_port,
            log_level="info",
            ssl_context_factory=_ssl_factory,
        )
    else:
        uv_config = uvicorn.Config(
            app=app,
            host=config.http_host,
            port=config.http_port,
            log_level="info",
        )

    return uvicorn.Server(uv_config)


__all__ = ["create_http_app", "start_http_server"]
