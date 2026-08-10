# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for Projects tools.

Ported from:
  tools/projects/SearchMyProjectsToolResponse.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class Project(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    key: str | None = None
    name: str | None = None


class Paging(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    page_index: int = Field(alias="pageIndex")
    page_size: int = Field(alias="pageSize")
    total: int
    has_next_page: bool = Field(alias="hasNextPage")


class SearchMyProjectsToolResponse(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    projects: list[Project]
    paging: Paging
