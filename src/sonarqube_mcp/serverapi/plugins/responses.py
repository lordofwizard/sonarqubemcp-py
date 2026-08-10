# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for the Plugins REST API.

Ported from:
  serverapi/plugins/response/InstalledPluginsResponse.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class Plugin(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    key: str
    sonar_lint_supported: bool = Field(alias="sonarLintSupported")
    filename: str
    hash: str


class InstalledPluginsResponse(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    plugins: list[Plugin]
