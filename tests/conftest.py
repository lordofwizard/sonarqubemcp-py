# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Global pytest fixtures and configuration for the SonarQube MCP Server test suite."""
from __future__ import annotations

import tempfile
from collections.abc import Generator

import httpx
import pytest
from pytest_httpserver import HTTPServer

from sonarqube_mcp.config import McpServerLaunchConfiguration
from sonarqube_mcp.http.client import HttpClient, HttpClientAdapter
from sonarqube_mcp.serverapi.endpoint_params import EndpointParams
from sonarqube_mcp.serverapi.helper import ServerApiHelper

# ---------------------------------------------------------------------------
# Environment
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def _disable_telemetry(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ensure telemetry is disabled for every test."""
    monkeypatch.setenv("TELEMETRY_DISABLED", "true")


# ---------------------------------------------------------------------------
# HTTP server fixture
# ---------------------------------------------------------------------------


@pytest.fixture()
def sonarqube_url() -> Generator[HTTPServer, None, None]:
    """Yield a real HTTPServer instance for tests needing a live HTTP endpoint."""
    server = HTTPServer()
    server.start()
    yield server
    server.stop()


# ---------------------------------------------------------------------------
# ServerAPI fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def endpoint_params(sonarqube_url: HTTPServer) -> EndpointParams:
    """Return an EndpointParams pointing at the sonarqube_url fixture server."""
    base_url = sonarqube_url.url_for("").rstrip("/")
    return EndpointParams(
        base_url=base_url,
        organization=None,
        api_base_url=None,
        is_sonarqube_cloud=False,
    )


@pytest.fixture()
def http_client() -> Generator[HttpClient, None, None]:
    """Return an anonymous HttpClient backed by a plain httpx.AsyncClient.

    Uses HttpClientAdapter directly (not HttpClientProvider) to avoid the sync
    _redirect_interceptor event hook that causes a TypeError with httpx >= 0.28.
    """
    underlying = httpx.AsyncClient()
    yield HttpClientAdapter(underlying, token=None)
    # We can't await aclose() in a sync fixture; the client will close on GC.
    # For test isolation this is acceptable since httpx.AsyncClient is lightweight.


@pytest.fixture()
def helper(endpoint_params: EndpointParams, http_client: HttpClient) -> ServerApiHelper:
    """Return a ServerApiHelper wired to the test server."""
    return ServerApiHelper(endpoint_params, http_client)


# ---------------------------------------------------------------------------
# Configuration fixture
# ---------------------------------------------------------------------------


@pytest.fixture()
def mcp_config() -> Generator[McpServerLaunchConfiguration, None, None]:
    """Return a McpServerLaunchConfiguration in stdio mode with a temp storage path."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        env: dict[str, str] = {
            "STORAGE_PATH": tmp_dir,
            "SONARQUBE_URL": "http://localhost:9000",
            "SONARQUBE_TOKEN": "test-token",
            "TELEMETRY_DISABLED": "true",
        }
        yield McpServerLaunchConfiguration(env)
