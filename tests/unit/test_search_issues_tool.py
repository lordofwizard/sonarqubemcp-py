# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Unit tests for SearchIssuesTool.

Ported from tools/issues/SearchIssuesToolTest.java.
Uses pytest_httpserver for the underlying HTTP stubbing and a lightweight
ServerApiProvider implementation.

Note: Tests use ``HttpClientAdapter`` directly (not ``HttpClientProvider``) to
avoid the sync ``_redirect_interceptor`` event hook which raises a TypeError
with httpx >= 0.28.  This is a known httpx API change; the source fix is in
a separate ticket.
"""
from __future__ import annotations

import json

import httpx
import pytest
from pytest_httpserver import HTTPServer

from sonarqube_mcp.http.client import HttpClientAdapter
from sonarqube_mcp.serverapi.endpoint_params import EndpointParams
from sonarqube_mcp.serverapi.helper import ServerApiHelper
from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.serverapi.server_api import ServerApi
from sonarqube_mcp.tools.base import _Arguments
from sonarqube_mcp.tools.issues.search_issues_tool import SearchIssuesTool

# ---------------------------------------------------------------------------
# Minimal in-test ServerApiProvider
# ---------------------------------------------------------------------------


class _FixedServerApiProvider(ServerApiProvider):
    """Provider that always returns a pre-built ServerApi (synchronously)."""

    def __init__(self, server_api: ServerApi) -> None:
        self._api = server_api

    async def get(self) -> ServerApi:
        return self._api


def _build_provider(sonarqube_url: HTTPServer) -> tuple[_FixedServerApiProvider, httpx.AsyncClient]:
    """Build a ServerApiProvider backed by the sonarqube_url fixture server.

    Returns (provider, underlying_client) so the caller can close the client.
    """
    base_url = sonarqube_url.url_for("").rstrip("/")
    params = EndpointParams(
        base_url=base_url,
        organization=None,
        api_base_url=None,
        is_sonarqube_cloud=False,
    )
    # Use a plain httpx.AsyncClient (no event hooks) to avoid the sync hook issue
    underlying = httpx.AsyncClient()
    http_client = HttpClientAdapter(underlying, token=None)
    helper = ServerApiHelper(params, http_client)
    server_api = ServerApi(helper, is_sonarqube_cloud=False)
    return _FixedServerApiProvider(server_api), underlying


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


def test_search_issues_tool_instantiation(sonarqube_url: HTTPServer) -> None:
    """SearchIssuesTool can be constructed and has the expected name."""
    provider, _underlying = _build_provider(sonarqube_url)
    tool = SearchIssuesTool(provider, is_sonarqube_cloud=False)
    assert tool.definition.name == "search_sonar_issues_in_projects"
    assert tool.definition.description is not None


@pytest.mark.asyncio
async def test_search_issues_tool_execute_success(sonarqube_url: HTTPServer) -> None:
    """SearchIssuesTool.execute() returns a successful CallToolResult with issue data."""
    payload = {
        "paging": {"pageIndex": 1, "pageSize": 100, "total": 1},
        "issues": [
            {
                "key": "TEST-123",
                "rule": "python:S001",
                "project": "my-proj",
                "component": "my-proj:src/main.py",
                "severity": "MAJOR",
                "status": "OPEN",
                "message": "Something is wrong",
            }
        ],
    }
    sonarqube_url.expect_request("/api/issues/search", method="GET").respond_with_json(payload)

    provider, underlying = _build_provider(sonarqube_url)
    try:
        tool = SearchIssuesTool(provider, is_sonarqube_cloud=False)
        args = _Arguments({})
        result = await tool.execute(args)
        ctr = result.to_call_tool_result()
    finally:
        await underlying.aclose()

    assert ctr.is_error is False or ctr.is_error is None
    # Text content should be valid JSON containing the issue key
    assert ctr.content
    text_content = ctr.content[0]
    assert hasattr(text_content, "text"), f"Content block missing text: {text_content!r}"
    raw_text: str = getattr(text_content, "text", "")
    data = json.loads(raw_text)
    issues = data.get("issues", [])
    assert len(issues) == 1
    assert issues[0]["key"] == "TEST-123"


@pytest.mark.asyncio
async def test_search_issues_tool_execute_empty_result(sonarqube_url: HTTPServer) -> None:
    """SearchIssuesTool.execute() handles empty issues list gracefully."""
    payload: dict[str, object] = {
        "paging": {"pageIndex": 1, "pageSize": 100, "total": 0},
        "issues": [],
    }
    sonarqube_url.expect_request("/api/issues/search", method="GET").respond_with_json(payload)

    provider, underlying = _build_provider(sonarqube_url)
    try:
        tool = SearchIssuesTool(provider, is_sonarqube_cloud=False)
        args = _Arguments({})
        result = await tool.execute(args)
        ctr = result.to_call_tool_result()
    finally:
        await underlying.aclose()

    assert ctr.is_error is False or ctr.is_error is None
    assert ctr.content
    raw_text2: str = ctr.content[0].text  # type: ignore[union-attr]
    data = json.loads(raw_text2)
    assert data["issues"] == []
    assert data["paging"]["total"] == 0
