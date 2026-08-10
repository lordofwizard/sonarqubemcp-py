# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for portfolio tools.

Ported from:
  tools/portfolios/ListPortfoliosToolResponse.java
"""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict


class ListPortfoliosPaging(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    pageIndex: int
    pageSize: int
    total: int


class CloudPortfolio(BaseModel):
    """Portfolio entry returned by SonarQube Cloud."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    id: str
    name: str
    description: str | None = None
    enterpriseId: str | None = None
    selection: str | None = None
    isDraft: bool | None = None
    draftStage: int | None = None
    tags: list[str] | None = None


class ServerPortfolio(BaseModel):
    """Portfolio entry returned by SonarQube Server."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    key: str
    name: str
    qualifier: str
    visibility: str
    isFavorite: bool | None = None


class ListPortfoliosToolResponse(BaseModel):
    """Top-level response for list_portfolios tool.

    The ``portfolios`` list holds either ``CloudPortfolio`` or
    ``ServerPortfolio`` items (serialised as plain dicts at runtime).
    """

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    portfolios: list[Any]
    paging: ListPortfoliosPaging | None = None
