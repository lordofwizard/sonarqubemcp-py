# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""AuthenticationFilter — FastAPI dependency that validates each HTTP request.

Mirrors AuthenticationFilter.java.  Validates the Bearer token (or legacy
SONARQUBE_TOKEN header), org, and read-only header; then returns a populated
TransportContext for the request.

Authentication modes:
- TOKEN (default): client provides a SonarQube token via
  ``Authorization: Bearer <token>`` (or deprecated ``SONARQUBE_TOKEN``).
- OAUTH: not yet implemented (returns 401).

Org validation (SonarQube Cloud only):
- If server-org is configured, the per-request SONARQUBE_ORG header must be absent.
- If server-org is not configured, the per-request SONARQUBE_ORG header is required.

Usage
-----
Declare as a FastAPI dependency::

    ctx = Depends(make_auth_dependency(auth_mode, is_cloud, server_org))
"""
from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable

from fastapi import Request

from sonarqube_mcp.authentication.auth_mode import AuthMode
from sonarqube_mcp.tools.base import ToolCategory
from sonarqube_mcp.transport.context import TransportContext

logger = logging.getLogger(__name__)

_AUTHORIZATION_HEADER = "Authorization"
_BEARER_PREFIX = "Bearer "
_SONARQUBE_TOKEN_HEADER = "SONARQUBE_TOKEN"
_SONARQUBE_ORG_HEADER = "SONARQUBE_ORG"
_SONARQUBE_TOOLSETS_HEADER = "SONARQUBE_TOOLSETS"
_SONARQUBE_READ_ONLY_HEADER = "SONARQUBE_READ_ONLY"


def _json_rpc_error(message: str) -> dict[str, object]:
    escaped = message.replace("\\", "\\\\").replace('"', '\\"')
    return {
        "jsonrpc": "2.0",
        "id": None,
        "error": {"code": -32000, "message": escaped},
    }


def extract_token(request: Request) -> str | None:
    """Extract token from Authorization: Bearer or legacy SONARQUBE_TOKEN header.

    Mirrors Java ``AuthenticationFilter.extractToken``.
    """
    auth = request.headers.get(_AUTHORIZATION_HEADER)
    if auth and auth.startswith(_BEARER_PREFIX):
        return auth[len(_BEARER_PREFIX):]
    legacy = request.headers.get(_SONARQUBE_TOKEN_HEADER)
    if legacy and legacy.strip():
        logger.warning(
            "Deprecated header SONARQUBE_TOKEN used. "
            "Please migrate to: Authorization: Bearer <token>"
        )
        return legacy.strip()
    return None


def make_auth_dependency(
    auth_mode: AuthMode,
    is_sonarqube_cloud: bool,
    server_org: str | None,
    server_toolsets: set[ToolCategory] | None = None,
    server_read_only: bool = False,
) -> Callable[[Request], Awaitable[TransportContext]]:
    """Return a FastAPI dependency callable configured for *auth_mode*.

    Parameters
    ----------
    auth_mode:
        The configured authentication mode (TOKEN or OAUTH).
    is_sonarqube_cloud:
        True when the server connects to SonarQube Cloud.
    server_org:
        Server-level organisation key; ``None`` when not configured at startup.
    server_toolsets:
        Server-level toolset filter; ``None`` means all defaults.
    server_read_only:
        Server-level read-only flag from SONARQUBE_READ_ONLY env var.
    """

    async def _dependency(request: Request) -> TransportContext:
        # OPTIONS pass-through (preflight)
        if request.method == "OPTIONS":
            return TransportContext.empty()

        if auth_mode == AuthMode.TOKEN:
            token = extract_token(request)
            if not token or not token.strip():
                logger.warning(
                    "Missing or empty SonarQube token for URI '%s'", request.url.path
                )
                raise _UnauthorizedError(
                    "SonarQube token required. "
                    "Provide via Authorization: Bearer <token> header."
                )

            # Org validation
            org = _validate_and_resolve_org(request, is_sonarqube_cloud, server_org)

            # read-only header validation
            read_only = _validate_and_resolve_read_only(
                request, server_read_only
            )

            # Toolsets header (narrows server-level filter — never expands it)
            toolsets = _resolve_toolsets(request, server_toolsets)

            return TransportContext(
                token=token.strip(),
                org=org,
                toolsets=toolsets,
                read_only=read_only,
            )

        if auth_mode == AuthMode.OAUTH:
            logger.warning("OAuth authentication attempted but not yet implemented")
            raise _UnauthorizedError("OAuth authentication not yet implemented")

        logger.warning("Unsupported authentication mode: %s", auth_mode)
        raise _UnauthorizedError("Unsupported authentication mode")

    return _dependency


def _validate_and_resolve_org(
    request: Request,
    is_sonarqube_cloud: bool,
    server_org: str | None,
) -> str | None:
    if not is_sonarqube_cloud:
        return None
    org_header = request.headers.get(_SONARQUBE_ORG_HEADER)
    if server_org is not None:
        if org_header and org_header.strip():
            logger.warning(
                "Rejected request with unexpected SONARQUBE_ORG header "
                "(server already has org configured)"
            )
            raise _BadRequestError(
                "The SONARQUBE_ORG header is not allowed: this server is already "
                "configured with an organization. Remove the SONARQUBE_ORG header "
                "from your request."
            )
        return server_org
    else:
        if not org_header or not org_header.strip():
            logger.warning("Rejected request missing required SONARQUBE_ORG header")
            raise _BadRequestError(
                "A SONARQUBE_ORG header is required: this server is not configured "
                "with a default organization. Provide your SonarQube Cloud "
                "organization key in the SONARQUBE_ORG request header."
            )
        return org_header.strip()


def _validate_and_resolve_read_only(
    request: Request,
    server_read_only: bool,
) -> bool:
    value = request.headers.get(_SONARQUBE_READ_ONLY_HEADER)
    if value and value.strip():
        trimmed = value.strip().lower()
        if trimmed not in ("true", "false"):
            logger.warning(
                "Rejected request with invalid SONARQUBE_READ_ONLY header value"
            )
            raise _BadRequestError(
                "Invalid SONARQUBE_READ_ONLY header value. "
                "Expected 'true' or 'false'."
            )
        per_request = trimmed == "true"
        # Per-request can only narrow (enable read-only), not disable server-level read-only
        return server_read_only or per_request
    return server_read_only


def _resolve_toolsets(
    request: Request,
    server_toolsets: set[ToolCategory] | None,
) -> set[ToolCategory]:
    header = request.headers.get(_SONARQUBE_TOOLSETS_HEADER)
    if header and header.strip():
        per_request = ToolCategory.parse_categories(header.strip())
        if server_toolsets:
            # Intersect: per-request can only narrow server-level set
            return per_request & server_toolsets
        return per_request
    return server_toolsets if server_toolsets is not None else ToolCategory.default_enabled()


# --------------------------------------------------------------------------- #
# Internal exception sentinels (translated to HTTP responses by error_handler) #
# --------------------------------------------------------------------------- #


class _UnauthorizedError(Exception):
    """Raised when authentication fails; translated to 401 by the error handler."""


class _BadRequestError(Exception):
    """Raised for malformed auth headers; translated to 400 by the error handler."""


def require_transport_context(
    auth_mode: AuthMode = AuthMode.TOKEN,
    is_sonarqube_cloud: bool = False,
    server_org: str | None = None,
    server_toolsets: set[ToolCategory] | None = None,
    server_read_only: bool = False,
) -> Callable[[Request], Awaitable[TransportContext]]:
    """Convenience wrapper around ``make_auth_dependency`` for use in tests."""
    return make_auth_dependency(
        auth_mode=auth_mode,
        is_sonarqube_cloud=is_sonarqube_cloud,
        server_org=server_org,
        server_toolsets=server_toolsets,
        server_read_only=server_read_only,
    )


__all__ = [
    "_BadRequestError",
    "_UnauthorizedError",
    "extract_token",
    "make_auth_dependency",
    "require_transport_context",
]
