# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for webhook tools.

Ported from:
  tools/webhooks/CreateWebhookToolResponse.java
  tools/webhooks/ListWebhooksToolResponse.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class CreateWebhookToolResponse(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    key: str
    name: str
    url: str
    hasSecret: bool


class ListWebhooksToolWebhook(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    key: str
    name: str
    url: str
    hasSecret: bool


class ListWebhooksToolResponse(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    webhooks: list[ListWebhooksToolWebhook]
