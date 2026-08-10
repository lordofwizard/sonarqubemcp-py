# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Integration test: stdio transport + in-memory MCP client.

Uses McpTestClient to spin up a SonarQubeMcpServer's MCP server object
in-process (no real stdin/stdout) and verifies that list_tools() returns
the expected tool names.
"""
from __future__ import annotations

import tempfile

import pytest
from pytest_httpserver import HTTPServer

from sonarqube_mcp.config import McpServerLaunchConfiguration
from sonarqube_mcp.transport.stdio import _build_mcp_server
from tests.harness.mcp_test_client import McpTestClient

# Expected tool that must always be present (issues category is default-enabled)
_EXPECTED_TOOL = "search_sonar_issues_in_projects"


def _build_config(base_url: str, tmp_dir: str) -> McpServerLaunchConfiguration:
    return McpServerLaunchConfiguration(
        {
            "STORAGE_PATH": tmp_dir,
            "SONARQUBE_URL": base_url,
            "SONARQUBE_TOKEN": "test-token",
            "TELEMETRY_DISABLED": "true",
        }
    )


@pytest.mark.asyncio
async def test_list_tools_returns_expected_tools(sonarqube_url: HTTPServer) -> None:
    """list_tools() via in-memory transport returns the expected tool names."""
    base_url = sonarqube_url.url_for("").rstrip("/")
    with tempfile.TemporaryDirectory() as tmp_dir:
        config = _build_config(base_url, tmp_dir)

        # Build a real SonarQubeMcpServer just for its tools + executor
        from sonarqube_mcp.server import SonarQubeMcpServer

        server_obj = SonarQubeMcpServer(
            {
                "STORAGE_PATH": tmp_dir,
                "SONARQUBE_URL": base_url,
                "SONARQUBE_TOKEN": "test-token",
                "TELEMETRY_DISABLED": "true",
            }
        )

        tools = server_obj.get_supported_tools()
        # Access private attribute via getattr to avoid strict mypy on private members
        executor = getattr(server_obj, "_tool_executor", None)
        assert executor is not None, "ToolExecutor must be initialized"

        mcp_server = _build_mcp_server(tools, executor, config)

        async with McpTestClient(mcp_server) as client:
            result = await client.list_tools()

        tool_names = {t.name for t in result.tools}
        assert _EXPECTED_TOOL in tool_names, (
            f"Expected '{_EXPECTED_TOOL}' in tools; got: {sorted(tool_names)}"
        )
        # The server should register at least 10 tools in default mode
        assert len(result.tools) >= 10, (
            f"Expected ≥10 tools; got {len(result.tools)}: {sorted(tool_names)}"
        )
