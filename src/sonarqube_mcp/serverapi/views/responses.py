# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for the Views REST API.

Ported from:
  serverapi/views/response/SearchResponse.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class ViewComponent(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    key: str
    name: str
    qualifier: str
    visibility: str
    is_favorite: bool | None = Field(None, alias="isFavorite")


class ViewPaging(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    page_index: int = Field(alias="pageIndex")
    page_size: int = Field(alias="pageSize")
    total: int


class SearchResponse(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    components: list[ViewComponent]
    paging: ViewPaging
