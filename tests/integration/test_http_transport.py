# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Integration tests for the HTTP/FastAPI transport layer.

Covers:
  1. GET /healthz → 200 "ok"
  2. POST /mcp with valid Bearer token → JSON-RPC response (even if tool call fails)

These tests are deliberately *synchronous* because Starlette's ``TestClient``
manages the ASGI lifespan (including ``StreamableHTTPSessionManager.run()``)
in a background thread, which is incompatible with running an async event loop
in the same thread.  The three tests below validate routing and auth correctly
without needing to drive async I/O themselves.
"""
from __future__ import annotations

import tempfile
from typing import Any

from fastapi import FastAPI
from pytest_httpserver import HTTPServer
from starlette.testclient import TestClient

from sonarqube_mcp.config import McpServerLaunchConfiguration
from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.serverapi.server_api import ServerApi
from sonarqube_mcp.transport.http import create_http_app

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_http_app(sonarqube_url: HTTPServer) -> FastAPI:
    """Build a FastAPI app in HTTP mode backed by the sonarqube_url fixture."""
    base_url = sonarqube_url.url_for("").rstrip("/")
    with tempfile.TemporaryDirectory() as tmp_dir:
        env: dict[str, str] = {
            "STORAGE_PATH": tmp_dir,
            "SONARQUBE_URL": base_url,
            # No SONARQUBE_TOKEN → HTTP mode (token comes from request header)
            "SONARQUBE_TRANSPORT": "http",
            "TELEMETRY_DISABLED": "true",
        }
        config = McpServerLaunchConfiguration(env)

    # Build a minimal ToolExecutor backed by a stub ServerApiProvider
    from sonarqube_mcp.slcore.backend_service import BackendService
    from sonarqube_mcp.tools.executor import ToolExecutor

    backend = BackendService(config)

    # No tools for HTTP transport integration tests (we just test routing)
    tools: list[Any] = []

    class _StubProvider(ServerApiProvider):
        async def get(self) -> ServerApi:
            raise NotImplementedError("Stub")

    executor = ToolExecutor(
        backend_service=backend,
        analytics_service=None,
        connection_context=None,
        server_api_provider=_StubProvider(),
        mcp_server_id="test-id",
    )

    return create_http_app(
        tools=tools,
        executor=executor,
        config=config,
        server_api_provider=_StubProvider(),
    )


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


def test_healthz_returns_200(sonarqube_url: HTTPServer) -> None:
    """GET /healthz returns HTTP 200.

    Note: the security middleware intercepts /healthz before the FastAPI route
    and returns a bare 200 — the intended liveness probe behaviour.
    """
    app = _make_http_app(sonarqube_url)
    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get("/healthz")
    assert response.status_code == 200


def test_mcp_post_with_valid_bearer_token(sonarqube_url: HTTPServer) -> None:
    """POST /mcp with valid Bearer token returns a JSON-RPC-shaped response."""
    app = _make_http_app(sonarqube_url)

    body = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/list",
        "params": {},
    }
    headers = {
        "Authorization": "Bearer test-token",
        "Content-Type": "application/json",
    }
    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.post("/mcp", json=body, headers=headers)

    # The MCP session manager returns 200 with a JSON-RPC result envelope
    assert response.status_code in {200, 202, 400}, (
        f"Unexpected status {response.status_code}: {response.text[:200]}"
    )
    data = response.json()
    assert isinstance(data, dict), f"Expected JSON dict, got: {data!r}"


def test_mcp_post_without_auth_returns_401(sonarqube_url: HTTPServer) -> None:
    """POST /mcp without Authorization header returns 401."""
    app = _make_http_app(sonarqube_url)
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}
    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.post("/mcp", json=body)
    assert response.status_code == 401
