# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for the Webhooks REST API.

Ported from:
  serverapi/webhooks/response/CreateResponse.java
  serverapi/webhooks/response/ListResponse.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class CreateWebhook(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    key: str
    name: str
    url: str
    has_secret: bool = Field(alias="hasSecret")


class CreateResponse(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    webhook: CreateWebhook


class ListWebhook(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    key: str
    name: str
    url: str
    has_secret: bool = Field(alias="hasSecret")


class ListResponse(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    webhooks: list[ListWebhook]
