# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Unit tests for IssuesApi using respx (httpx-native mocking).

Ported from ServerApiTests.java / IssuesApi-related tests.
"""
from __future__ import annotations

import httpx
import pytest
import respx

from sonarqube_mcp.http.client import HttpClientAdapter
from sonarqube_mcp.serverapi.endpoint_params import EndpointParams
from sonarqube_mcp.serverapi.exception import UnauthorizedException
from sonarqube_mcp.serverapi.helper import ServerApiHelper
from sonarqube_mcp.serverapi.issues.api import IssuesApi, SearchParams


def _make_helper(base_url: str) -> tuple[ServerApiHelper, httpx.AsyncClient]:
    """Build a ServerApiHelper wired to *base_url* using a real httpx.AsyncClient."""
    params = EndpointParams(
        base_url=base_url,
        organization=None,
        api_base_url=None,
        is_sonarqube_cloud=False,
    )
    underlying = httpx.AsyncClient()
    client = HttpClientAdapter(underlying, token="test-token")
    helper = ServerApiHelper(params, client)
    return helper, underlying


@pytest.mark.asyncio
async def test_search_issues_success() -> None:
    """IssuesApi.search() parses a successful JSON response."""
    payload = {
        "paging": {"pageIndex": 1, "pageSize": 100, "total": 1},
        "issues": [
            {
                "key": "AXk1",
                "rule": "python:S1234",
                "project": "my-proj",
                "component": "my-proj:src/foo.py",
                "severity": "MAJOR",
                "status": "OPEN",
                "message": "Fix this",
            }
        ],
    }
    with respx.mock(base_url="http://sonarqube.test") as mock_router:
        mock_router.get("/api/issues/search").mock(
            return_value=httpx.Response(200, json=payload)
        )
        helper, underlying = _make_helper("http://sonarqube.test")
        api = IssuesApi(helper)
        try:
            result = await api.search(SearchParams.model_validate({}))
        finally:
            await underlying.aclose()

    assert result.paging is not None
    assert result.paging.total == 1
    assert result.issues is not None
    assert len(result.issues) == 1
    assert result.issues[0].key == "AXk1"
    assert result.issues[0].severity == "MAJOR"


@pytest.mark.asyncio
async def test_search_issues_401_raises_unauthorized() -> None:
    """IssuesApi.search() raises UnauthorizedException on HTTP 401."""
    with respx.mock(base_url="http://sonarqube.test") as mock_router:
        mock_router.get("/api/issues/search").mock(
            return_value=httpx.Response(401, text="Unauthorized")
        )
        helper, underlying = _make_helper("http://sonarqube.test")
        api = IssuesApi(helper)
        try:
            with pytest.raises(UnauthorizedException):
                await api.search(SearchParams.model_validate({}))
        finally:
            await underlying.aclose()
