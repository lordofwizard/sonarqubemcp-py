# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for the Enterprises REST API.

Ported from:
  serverapi/enterprises/response/ListResponse.java
  serverapi/enterprises/response/PortfoliosResponse.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class Enterprise(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    id: str
    key: str
    name: str
    avatar: str | None = None
    default_portfolio_permission_template_id: str | None = Field(
        None, alias="defaultPortfolioPermissionTemplateId"
    )


class ListResponse(BaseModel):
    """Wraps the direct enterprise array returned by the API."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    enterprises: list[Enterprise]


class PortfolioProject(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    branch_id: str = Field(alias="branchId")
    id: str


class Portfolio(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    id: str
    enterprise_id: str | None = Field(None, alias="enterpriseId")
    name: str
    description: str | None = None
    selection: str | None = None
    favorite_id: str | None = Field(None, alias="favoriteId")
    tags: list[str] | None = None
    projects: list[PortfolioProject] | None = None
    is_draft: bool | None = Field(None, alias="isDraft")
    draft_stage: int | None = Field(None, alias="draftStage")


class PortfoliosPage(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    page_index: int = Field(alias="pageIndex")
    page_size: int = Field(alias="pageSize")
    total: int


class PortfoliosResponse(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    portfolios: list[Portfolio]
    page: PortfoliosPage | None = None
