# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for system tools.

Ported from:
  tools/system/SystemHealthToolResponse.java
  tools/system/SystemInfoToolResponse.java
  tools/system/SystemLogsToolResponse.java
  tools/system/SystemPingToolResponse.java
  tools/system/SystemStatusToolResponse.java
"""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict


class SystemHealthCause(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    message: str


class SystemHealthNode(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    name: str
    type: str
    health: str
    host: str
    port: int
    startedAt: str
    causes: list[SystemHealthCause] | None = None


class SystemHealthToolResponse(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    health: str
    causes: list[SystemHealthCause] | None = None
    nodes: list[SystemHealthNode] | None = None


class SystemInfoSection(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    name: str
    attributes: dict[str, Any]


class SystemInfoToolResponse(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    sections: list[SystemInfoSection]


class SystemLogsToolResponse(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    logType: str
    content: str


class SystemPingToolResponse(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    response: str


class SystemStatusToolResponse(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    status: str
    description: str
    id: str
    version: str
