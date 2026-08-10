# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""ToolInvocationResult — data record for a completed tool invocation.

Ported from analytics/ToolInvocationResult.java (record).
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ToolInvocationResult:
    """Immutable record capturing the outcome of a single tool invocation.

    Used to build analytics events after ``ToolExecutor.execute()`` returns.
    """

    invocation_id: str
    tool_name: str
    organization_uuid_v4: str | None
    sqs_installation_id: str | None
    user_uuid: str | None
    calling_agent_name: str | None
    calling_agent_version: str | None
    tool_execution_duration_ms: int
    is_successful: bool
    error_type: str | None
    response_size_bytes: int
    invocation_timestamp: int


__all__ = ["ToolInvocationResult"]
