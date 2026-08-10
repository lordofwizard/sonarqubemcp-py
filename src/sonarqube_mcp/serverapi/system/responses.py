# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for the System REST API.

Ported from:
  serverapi/system/response/HealthResponse.java
  serverapi/system/response/InfoResponse.java
  serverapi/system/response/StatusResponse.java
"""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class HealthCause(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    message: str


class HealthNode(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    name: str
    type: str
    host: str
    port: int
    started_at: str = Field(alias="startedAt")
    health: str
    causes: list[HealthCause] | None = None


class HealthResponse(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    health: str
    causes: list[HealthCause] | None = None
    nodes: list[HealthNode] | None = None


class InfoResponse(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    health: str | None = Field(None, alias="Health")
    health_causes: list[str] | None = Field(None, alias="Health Causes")
    system: dict[str, Any] | None = Field(None, alias="System")
    database: dict[str, Any] | None = Field(None, alias="Database")
    bundled: dict[str, Any] | None = Field(None, alias="Bundled")
    plugins: dict[str, Any] | None = Field(None, alias="Plugins")
    web_jvm_state: dict[str, Any] | None = Field(None, alias="Web JVM State")
    web_database_connection: dict[str, Any] | None = Field(None, alias="Web Database Connection")
    web_logging: dict[str, Any] | None = Field(None, alias="Web Logging")
    web_jvm_properties: dict[str, Any] | None = Field(None, alias="Web JVM Properties")
    compute_engine_tasks: dict[str, Any] | None = Field(None, alias="Compute Engine Tasks")
    compute_engine_jvm_state: dict[str, Any] | None = Field(None, alias="Compute Engine JVM State")
    compute_engine_database_connection: dict[str, Any] | None = Field(None, alias="Compute Engine Database Connection")
    compute_engine_logging: dict[str, Any] | None = Field(None, alias="Compute Engine Logging")
    compute_engine_jvm_properties: dict[str, Any] | None = Field(None, alias="Compute Engine JVM Properties")
    search_state: dict[str, Any] | None = Field(None, alias="Search State")
    search_indexes: dict[str, Any] | None = Field(None, alias="Search Indexes")
    alms: dict[str, Any] | None = Field(None, alias="ALMs")
    server_push_connections: dict[str, Any] | None = Field(None, alias="Server Push Connections")
    settings: dict[str, Any] | None = Field(None, alias="Settings")


class StatusResponse(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    id: str
    version: str
    status: str
