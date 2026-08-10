# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""McpToolInvokedEvent — analytics event for MCP tool invocations.

Ported from analytics/McpToolInvokedEvent.java.
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from sonarqube_mcp.analytics.event import AnalyticsEvent

_EVENT_TYPE = "Analytics.Mcp.McpToolInvoked"
_EVENT_VERSION = "1"


class McpToolInvokedEvent(BaseModel, AnalyticsEvent):
    """Pydantic model for the McpToolInvoked analytics event.

    JSON field names match the Java @JsonProperty annotations exactly.
    Fields annotated @Nullable in Java are ``str | None`` here.
    """

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    invocation_id: str = Field(alias="invocation_id")
    tool_name: str = Field(alias="tool_name")
    connection_type: str = Field(alias="connection_type")
    organization_uuid_v4: str | None = Field(default=None, alias="organization_uuid_v4")
    sqs_installation_id: str | None = Field(default=None, alias="sqs_installation_id")
    user_uuid: str | None = Field(default=None, alias="user_uuid")
    mcp_server_id: str = Field(alias="mcp_server_id")
    mcp_server_version: str = Field(alias="mcp_server_version")
    transport_mode: str = Field(alias="transport_mode")
    calling_agent_name: str | None = Field(default=None, alias="calling_agent_name")
    calling_agent_version: str | None = Field(default=None, alias="calling_agent_version")
    tool_execution_duration_ms: int = Field(alias="tool_execution_duration_ms")
    is_successful: bool = Field(alias="is_successful")
    error_type: str | None = Field(default=None, alias="error_type")
    response_size_bytes: int = Field(alias="response_size_bytes")
    container_arch: str | None = Field(default=None, alias="container_arch")
    invocation_timestamp: int = Field(alias="invocation_timestamp")

    def event_type(self) -> str:
        return _EVENT_TYPE

    def event_version(self) -> str:
        return _EVENT_VERSION


__all__ = ["McpToolInvokedEvent"]
