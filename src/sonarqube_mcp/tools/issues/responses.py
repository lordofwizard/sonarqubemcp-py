# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for Issues tools.

Ported from:
  tools/issues/SearchIssuesToolResponse.java
  tools/issues/ChangeIssueStatusToolResponse.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class TextRange(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    start_line: int = Field(alias="startLine")
    end_line: int = Field(alias="endLine")


class Issue(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    key: str | None = None
    rule: str | None = None
    project: str | None = None
    component: str | None = None
    severity: str | None = None
    status: str | None = None
    message: str | None = None
    clean_code_attribute: str | None = Field(None, alias="cleanCodeAttribute")
    clean_code_attribute_category: str | None = Field(None, alias="cleanCodeAttributeCategory")
    author: str | None = None
    creation_date: str | None = Field(None, alias="creationDate")
    text_range: TextRange | None = Field(None, alias="textRange")


class Paging(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    page_index: int = Field(alias="pageIndex")
    page_size: int = Field(alias="pageSize")
    total: int


class SearchIssuesToolResponse(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    issues: list[Issue]
    paging: Paging


class ChangeIssueStatusToolResponse(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    success: bool
    message: str
    issue_key: str = Field(alias="issueKey")
    new_status: str = Field(alias="newStatus")
