# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Global exception handler — mirrors ErrorHandlingFilter.java.

Converts unhandled exceptions into spec-compliant JSON-RPC error responses.
Per the MCP Streamable HTTP spec the server MUST return Content-Type:
application/json with a JSON object for JSON-RPC requests.  Without this
handler, unhandled exceptions produce FastAPI's default HTML error page,
violating that requirement.

Registered as the outermost Starlette exception handler so it catches
errors from all layers: security middleware, auth middleware, and the MCP
handler itself.
"""
from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.responses import Response

from sonarqube_mcp.serverapi.exception import (
    ForbiddenException,
    NotFoundException,
    ServerInternalErrorException,
    UnauthorizedException,
)
from sonarqube_mcp.slcore.exceptions import SonarLintUnavailableError

logger = logging.getLogger(__name__)

# JSON-RPC 2.0 standard error codes
_INTERNAL_ERROR = -32603
_INVALID_REQUEST = -32600
_METHOD_NOT_FOUND = -32601


def _json_rpc_error(code: int, message: str) -> dict[str, object]:
    return {
        "jsonrpc": "2.0",
        "id": None,
        "error": {"code": code, "message": message},
    }


def _error_response(status_code: int, code: int, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=_json_rpc_error(code, message),
        headers={"Content-Type": "application/json"},
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Register all MCP transport exception handlers on *app*.

    Order: most-specific exceptions first so that the generic handler
    does not shadow them.
    """

    @app.exception_handler(SonarLintUnavailableError)
    async def handle_sonarlint_unavailable(
        request: Request, exc: SonarLintUnavailableError
    ) -> Response:
        logger.warning("SonarLint Core unavailable: %s", exc)
        return _error_response(
            503,
            _INTERNAL_ERROR,
            f"Local analysis unavailable: {exc}",
        )

    @app.exception_handler(UnauthorizedException)
    async def handle_unauthorized(
        request: Request, exc: UnauthorizedException
    ) -> Response:
        logger.warning("Unauthorized: %s", exc)
        return _error_response(401, -32000, str(exc))

    @app.exception_handler(ForbiddenException)
    async def handle_forbidden(request: Request, exc: ForbiddenException) -> Response:
        logger.warning("Forbidden: %s", exc)
        return _error_response(403, -32000, str(exc))

    @app.exception_handler(NotFoundException)
    async def handle_not_found(request: Request, exc: NotFoundException) -> Response:
        logger.warning("Not found: %s", exc)
        return _error_response(404, _METHOD_NOT_FOUND, str(exc))

    @app.exception_handler(ServerInternalErrorException)
    async def handle_server_internal(
        request: Request, exc: ServerInternalErrorException
    ) -> Response:
        logger.error("Server internal error: %s", exc)
        return _error_response(500, _INTERNAL_ERROR, str(exc))

    @app.exception_handler(ValueError)
    async def handle_value_error(request: Request, exc: ValueError) -> Response:
        logger.warning("Invalid request value: %s", exc)
        return _error_response(400, _INVALID_REQUEST, str(exc))

    @app.exception_handler(Exception)
    async def handle_generic(request: Request, exc: Exception) -> Response:
        logger.error("Unhandled exception in request pipeline", exc_info=exc)
        return _error_response(500, _INTERNAL_ERROR, "Internal error")


__all__ = ["register_exception_handlers"]
