# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""McpSecurityFilter — Starlette middleware that enforces Origin + Host validation.

Mirrors McpSecurityFilter.java.  Prevents DNS rebinding attacks on local
deployments by rejecting requests whose Origin header is non-localhost when
the server is bound to a local interface.

Allowed-origins logic (identical to Java):
- Origin absent or blank → allowed (native MCP clients, curl, etc.)
- Non-local binding (e.g. 0.0.0.0 in a container) → allowed (exposed intentionally)
- Request carries a Bearer token → allowed (authenticated client)
- Request is an OAuth bootstrap (path == /mcp or /.well-known/*) → allowed
- Origin is localhost (http[s]://localhost, http[s]://127.0.0.1, http[s]://[::1]) → allowed
- Origin in extra_allowed_origins → allowed
- Otherwise → 403
"""
from __future__ import annotations

import json
import logging
from urllib.parse import urlparse

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp

logger = logging.getLogger(__name__)

# ---- constants ----

_HEALTH_ENDPOINT = "/health"
_HEALTHZ_ENDPOINT = "/healthz"
_INFO_ENDPOINT = "/info"
_MCP_ENDPOINT = "/mcp"
_WELL_KNOWN_PREFIX = "/.well-known/"
_BEARER_PREFIX = "Bearer "
_AUTHORIZATION_HEADER = "Authorization"
_SONARQUBE_TOKEN_HEADER = "SONARQUBE_TOKEN"

_ALLOWED_LOCALHOST_HOSTS: frozenset[str] = frozenset(
    {"localhost", "127.0.0.1", "[::1]"}
)


def _json_rpc_error(message: str) -> str:
    escaped = message.replace("\\", "\\\\").replace('"', '\\"')
    return (
        '{"jsonrpc":"2.0","id":null,'
        f'"error":{{"code":-32000,"message":"{escaped}"}}}}'
    )


def _escape_json(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')


def _is_local_binding(host_binding: str) -> bool:
    return host_binding in ("127.0.0.1", "localhost", "0.0.0.0")


def _is_localhost_origin(origin: str) -> bool:
    """Return True when *origin* is a valid http[s]://localhost URL."""
    try:
        parsed = urlparse(origin)
        if parsed.scheme not in ("http", "https"):
            return False
        host = parsed.hostname or ""
        return host in _ALLOWED_LOCALHOST_HOSTS
    except ValueError:
        logger.warning("Rejected malformed origin: %s", origin)
        return False


def _extract_token_from_headers(request: Request) -> str | None:
    auth = request.headers.get(_AUTHORIZATION_HEADER)
    if auth and auth.startswith(_BEARER_PREFIX):
        return auth[len(_BEARER_PREFIX):]
    legacy = request.headers.get(_SONARQUBE_TOKEN_HEADER)
    if legacy and legacy.strip():
        return legacy
    return None


def _is_oauth_bootstrap_request(path: str) -> bool:
    return path == _MCP_ENDPOINT or path.startswith(_WELL_KNOWN_PREFIX)


class McpSecurityFilterMiddleware(BaseHTTPMiddleware):
    """Starlette middleware enforcing Origin/Host security rules.

    Parameters
    ----------
    app:
        The ASGI application to wrap.
    host_binding:
        The host the HTTP server is bound to (e.g. ``127.0.0.1``, ``0.0.0.0``).
    extra_allowed_origins:
        Additional origins to allow beyond the localhost defaults.
    server_version:
        Server version string used in the ``/info`` JSON response.
    """

    def __init__(
        self,
        app: ASGIApp,
        *,
        host_binding: str = "127.0.0.1",
        extra_allowed_origins: list[str] | None = None,
        server_version: str = "0.0.0-dev",
    ) -> None:
        super().__init__(app)
        self._host_binding = host_binding
        self._extra_allowed_origins: frozenset[str] = frozenset(
            extra_allowed_origins or []
        )
        self._server_version = server_version
        if self._extra_allowed_origins:
            logger.info(
                "MCP HTTP server configured with additional allowed origins: %s",
                self._extra_allowed_origins,
            )

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        path = request.url.path

        # Liveness endpoint — bypass all checks
        if path in (_HEALTH_ENDPOINT, _HEALTHZ_ENDPOINT):
            return Response(status_code=200)

        # Info endpoint
        if path == _INFO_ENDPOINT:
            body = json.dumps({"version": self._server_version})
            return Response(
                content=body,
                status_code=200,
                media_type="application/json",
            )

        origin: str | None = request.headers.get("Origin")
        is_options = request.method == "OPTIONS"

        if not self._is_origin_allowed(request, origin):
            logger.warning("Rejected request from disallowed origin: %s", origin)
            return Response(
                content=_json_rpc_error("Origin not allowed"),
                status_code=403,
                media_type="application/json",
            )

        # Build CORS headers
        cors_headers: dict[str, str] = {}
        if origin and self._is_origin_in_allowlist(origin):
            cors_headers["Access-Control-Allow-Origin"] = origin
        elif is_options:
            cors_headers["Access-Control-Allow-Origin"] = "*"

        cors_headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
        cors_headers["Access-Control-Allow-Headers"] = (
            "Content-Type, Accept, Authorization, SONARQUBE_TOKEN, "
            "SONARQUBE_ORG, MCP-Protocol-Version"
        )
        cors_headers["Access-Control-Max-Age"] = "3600"

        if is_options:
            return Response(status_code=200, headers=cors_headers)

        # Pass through to next middleware / endpoint

        response: Response = await call_next(request)
        for k, v in cors_headers.items():
            response.headers[k] = v
        return response

    def _is_origin_allowed(self, request: Request, origin: str | None) -> bool:
        if not origin or not origin.strip():
            return True
        if not _is_local_binding(self._host_binding):
            return True
        if _extract_token_from_headers(request) is not None:
            return True
        if _is_oauth_bootstrap_request(request.url.path):
            return True
        return self._is_origin_in_allowlist(origin)

    def _is_origin_in_allowlist(self, origin: str) -> bool:
        if origin in self._extra_allowed_origins:
            return True
        if _is_local_binding(self._host_binding):
            return _is_localhost_origin(origin)
        return False


__all__ = ["McpSecurityFilterMiddleware"]
