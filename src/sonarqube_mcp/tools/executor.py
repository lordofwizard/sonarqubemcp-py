# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""ToolExecutor — executes a tool, handles exceptions, and emits analytics.

Ported from tools/ToolExecutor.java.
"""
from __future__ import annotations

import asyncio
import logging
import time
import uuid
from typing import Any

import mcp.types

from sonarqube_mcp.analytics.connection_context import ConnectionContext
from sonarqube_mcp.analytics.service import AnalyticsService
from sonarqube_mcp.analytics.tool_invocation_result import ToolInvocationResult
from sonarqube_mcp.serverapi.exception import (
    ForbiddenException,
    NotFoundException,
    ServerApiException,
    ServerInternalErrorException,
    UnauthorizedException,
)
from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.slcore.backend_service import BackendService
from sonarqube_mcp.tools.base import Tool, _Result
from sonarqube_mcp.tools.exceptions import MissingRequiredArgumentException

logger = logging.getLogger(__name__)


class _InvocationMetrics:
    __slots__ = (
        "duration_ms",
        "error_type",
        "invocation_id",
        "invocation_timestamp",
        "response_size_bytes",
        "successful",
    )

    def __init__(
        self,
        invocation_id: str,
        duration_ms: int,
        successful: bool,
        error_type: str | None,
        response_size_bytes: int,
        invocation_timestamp: int,
    ) -> None:
        self.invocation_id = invocation_id
        self.duration_ms = duration_ms
        self.successful = successful
        self.error_type = error_type
        self.response_size_bytes = response_size_bytes
        self.invocation_timestamp = invocation_timestamp


class ToolExecutor:
    """Executes tools, handles errors, and dispatches analytics events.

    Parameters
    ----------
    backend_service:
        The SLCore backend stub (used for ``notify_tool_called``).
    analytics_service:
        Optional analytics dispatcher; ``None`` disables analytics.
    connection_context:
        Pre-resolved stdio context; ``None`` in HTTP mode.
    server_api_provider:
        Async provider for HTTP-mode ``ServerApi``; ``None`` in stdio mode.
    mcp_server_id:
        Added to the ``_meta`` field for proxied-server correlation.
    """

    def __init__(
        self,
        backend_service: BackendService,
        analytics_service: AnalyticsService | None = None,
        connection_context: ConnectionContext | None = None,
        server_api_provider: ServerApiProvider | None = None,
        mcp_server_id: str | None = None,
    ) -> None:
        self._backend_service = backend_service
        self._analytics_service = analytics_service
        self._stdio_context = connection_context
        self._server_api_provider = server_api_provider
        self._mcp_server_id = mcp_server_id

    async def execute(
        self,
        tool: Tool,
        tool_request: mcp.types.CallToolRequest,
    ) -> mcp.types.CallToolResult:
        """Execute *tool* and return the MCP ``CallToolResult``.

        Faithfully mirrors Java ``ToolExecutor.execute``:
        - builds invocation_id + meta
        - calls ``tool.execute``
        - handles exceptions → ``_Result.failure``
        - notifies backend + analytics
        """
        tool_name = tool.definition.name
        logger.info("Tool called: %s", tool_name)

        invocation_timestamp = int(time.time() * 1000)
        invocation_id = str(uuid.uuid4())

        meta: dict[str, Any] = {}
        request_meta: Any = tool_request.params.meta
        if request_meta is not None:
            # RequestParamsMeta may expose arbitrary keys via model_dump (pydantic) or as a dict
            dump = getattr(request_meta, "model_dump", None)
            if callable(dump):
                meta.update({k: v for k, v in dump().items() if v is not None})
            elif isinstance(request_meta, dict):
                meta.update(request_meta)
        meta["invocation_id"] = invocation_id
        if self._mcp_server_id is not None:
            meta["mcp_server_id"] = self._mcp_server_id

        arguments = tool_request.params.arguments or {}
        error_type: str | None = None
        result: _Result

        try:
            result = await tool.execute(Tool.Arguments(arguments, meta))
            _log_success(tool_name, invocation_timestamp)
        except Exception as exc:  # noqa: BLE001
            error_type = _resolve_error_type(exc)
            result = _handle_execution_error(exc, tool_name, invocation_timestamp)

        duration_ms = int(time.time() * 1000) - invocation_timestamp
        successful = not result.is_error()
        call_tool_result = result.to_call_tool_result()
        response_size_bytes = _compute_response_size_bytes(call_tool_result)

        self._backend_service.notify_tool_called(
            "mcp_" + tool.definition.name, successful
        )

        metrics = _InvocationMetrics(
            invocation_id=invocation_id,
            duration_ms=duration_ms,
            successful=successful,
            error_type=error_type,
            response_size_bytes=response_size_bytes,
            invocation_timestamp=invocation_timestamp,
        )
        asyncio.ensure_future(self._notify_analytics(tool_name, metrics))

        return call_tool_result

    async def _notify_analytics(
        self, tool_name: str, metrics: _InvocationMetrics
    ) -> None:
        service = self._analytics_service
        if service is None:
            return

        if self._server_api_provider is not None:
            # HTTP mode — resolve context asynchronously
            try:
                server_api = await self._server_api_provider.get()
            except Exception as exc:  # noqa: BLE001
                logger.debug(
                    "Failed to obtain ServerApi for analytics context, skipping event for tool %s: %s",
                    tool_name,
                    exc,
                )
                return
            ctx = ConnectionContext.empty()
            try:
                await ctx.resolve_from(server_api)
            except Exception as exc:  # noqa: BLE001
                logger.debug(
                    "Failed to resolve HTTP connection context for analytics: %s", exc
                )
            await _dispatch_analytics_event(service, tool_name, ctx, metrics)
        elif self._stdio_context is not None:
            # stdio mode — context already resolved at startup
            await _dispatch_analytics_event(
                service, tool_name, self._stdio_context, metrics
            )


# --------------------------------------------------------------------------- #
# Module-level helpers                                                         #
# --------------------------------------------------------------------------- #


async def _dispatch_analytics_event(
    service: AnalyticsService,
    tool_name: str,
    ctx: ConnectionContext,
    metrics: _InvocationMetrics,
) -> None:
    try:
        await service.notify_tool_invoked(
            ToolInvocationResult(
                invocation_id=metrics.invocation_id,
                tool_name=tool_name,
                organization_uuid_v4=ctx.get_organization_uuid_v4(),
                sqs_installation_id=ctx.get_sqs_installation_id(),
                user_uuid=ctx.get_user_uuid(),
                calling_agent_name=ctx.get_calling_agent_name(),
                calling_agent_version=ctx.get_calling_agent_version(),
                tool_execution_duration_ms=metrics.duration_ms,
                is_successful=metrics.successful,
                error_type=metrics.error_type,
                response_size_bytes=metrics.response_size_bytes,
                invocation_timestamp=metrics.invocation_timestamp,
            )
        )
    except Exception as exc:  # noqa: BLE001
        logger.debug(
            "Failed to send analytics event for tool %s: %s", tool_name, exc
        )


def _compute_response_size_bytes(
    call_tool_result: mcp.types.CallToolResult,) -> int:
    total = 0
    for content in call_tool_result.content:
        if isinstance(content, mcp.types.TextContent):
            total += len(content.text.encode("utf-8"))
    return total


def _log_success(tool_name: str, start_time_ms: int) -> None:
    execution_time = int(time.time() * 1000) - start_time_ms
    logger.info(
        "Tool completed: %s (execution time: %dms)", tool_name, execution_time
    )


def _handle_execution_error(
    exc: Exception, tool_name: str, start_time_ms: int
) -> _Result:
    execution_time = int(time.time() * 1000) - start_time_ms
    message = _format_error_message(exc)
    logger.error(
        "Tool failed: %s (execution time: %dms): %s",
        tool_name,
        execution_time,
        exc,
    )
    return _Result.failure(f"An error occurred during the tool execution: {message}")


def _resolve_error_type(exc: Exception) -> str:
    if isinstance(exc, UnauthorizedException):
        return "unauthorized"
    if isinstance(exc, ForbiddenException):
        return "forbidden"
    if isinstance(exc, NotFoundException):
        return "not_found"
    if isinstance(exc, ServerInternalErrorException):
        return "server_error"
    if isinstance(exc, ServerApiException):
        return "server_api_error"
    if isinstance(exc, MissingRequiredArgumentException):
        return "missing_argument"
    if isinstance(exc, (ValueError, TypeError)):
        return "invalid_argument"
    return "unknown"


def _format_error_message(exc: Exception) -> str:
    if isinstance(exc, UnauthorizedException):
        return (
            str(exc)
            + ". Please verify your token is valid and has the correct permissions."
        )
    if isinstance(exc, ForbiddenException):
        return (
            str(exc)
            + ". Please verify your token has the required permissions for this operation."
        )
    if isinstance(exc, NotFoundException):
        return (
            str(exc)
            + ". Please verify your token is valid and the requested resource exists."
        )
    return str(exc)


__all__ = ["ToolExecutor"]
