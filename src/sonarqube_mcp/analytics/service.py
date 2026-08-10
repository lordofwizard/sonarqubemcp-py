# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""AnalyticsService — dispatches analytics events via AnalyticsClient.

Ported from analytics/AnalyticsService.java.
"""
from __future__ import annotations

import logging
import platform

from sonarqube_mcp.analytics.client import AnalyticsClient
from sonarqube_mcp.analytics.mcp_tool_invoked_event import McpToolInvokedEvent
from sonarqube_mcp.analytics.tool_invocation_result import ToolInvocationResult

logger = logging.getLogger(__name__)

_CONNECTION_TYPE_SQC = "SQC"
_CONNECTION_TYPE_SQS = "SQS"


def _resolve_transport_mode(is_http_enabled: bool, is_https_enabled: bool) -> str:
    if not is_http_enabled:
        return "stdio"
    return "https" if is_https_enabled else "http"


def _resolve_container_arch() -> str | None:
    machine = platform.machine().lower()
    if machine in ("amd64", "x86_64"):
        return "amd64"
    if machine in ("aarch64", "arm64"):
        return "arm64"
    return None


class AnalyticsService:
    """Sends McpToolInvoked analytics events asynchronously.

    Errors are silently swallowed so analytics never affects tool responses.
    """

    def __init__(
        self,
        client: AnalyticsClient,
        mcp_server_id: str,
        mcp_server_version: str,
        is_http_enabled: bool,
        is_https_enabled: bool,
        is_sonarqube_cloud: bool,
    ) -> None:
        self._client = client
        self._mcp_server_id = mcp_server_id
        self._mcp_server_version = mcp_server_version
        self._transport_mode = _resolve_transport_mode(is_http_enabled, is_https_enabled)
        self._is_sonarqube_cloud = is_sonarqube_cloud
        self._container_arch = _resolve_container_arch()

    async def notify_tool_invoked(self, result: ToolInvocationResult) -> None:
        """Build and send a ``McpToolInvokedEvent`` for the given result."""
        connection_type = (
            _CONNECTION_TYPE_SQC if self._is_sonarqube_cloud else _CONNECTION_TYPE_SQS
        )

        event = McpToolInvokedEvent(
            invocation_id=result.invocation_id,
            tool_name=result.tool_name,
            connection_type=connection_type,
            organization_uuid_v4=result.organization_uuid_v4 if self._is_sonarqube_cloud else None,
            sqs_installation_id=None if self._is_sonarqube_cloud else result.sqs_installation_id,
            user_uuid=result.user_uuid,
            mcp_server_id=self._mcp_server_id,
            mcp_server_version=self._mcp_server_version,
            transport_mode=self._transport_mode,
            calling_agent_name=result.calling_agent_name,
            calling_agent_version=result.calling_agent_version,
            tool_execution_duration_ms=result.tool_execution_duration_ms,
            is_successful=result.is_successful,
            error_type=result.error_type,
            response_size_bytes=result.response_size_bytes,
            container_arch=self._container_arch,
            invocation_timestamp=result.invocation_timestamp,
        )

        await self._client.post_event(event)

    async def shutdown(self) -> None:
        """Async no-op shutdown (no thread pool to drain in Python)."""
        logger.debug("AnalyticsService shutdown")


__all__ = ["AnalyticsService"]
