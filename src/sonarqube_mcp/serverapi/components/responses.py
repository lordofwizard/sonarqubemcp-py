# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for the Components REST API.

Ported from:
  serverapi/components/response/SearchResponse.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class Paging(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    page_index: int | None = Field(None, alias="pageIndex")
    page_size: int | None = Field(None, alias="pageSize")
    total: int | None = None


class Component(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    organization: str | None = None
    key: str | None = None
    qualifier: str | None = None
    name: str | None = None
    project: str | None = None


class SearchResponse(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    paging: Paging | None = None
    components: list[Component] | None = None
