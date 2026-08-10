# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for the Issues REST API.

Ported from:
  serverapi/issues/response/SearchResponse.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class Paging(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    page_index: int | None = Field(None, alias="pageIndex")
    page_size: int | None = Field(None, alias="pageSize")
    total: int | None = None


class TextRange(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    start_line: int | None = Field(None, alias="startLine")
    end_line: int | None = Field(None, alias="endLine")
    start_offset: int | None = Field(None, alias="startOffset")
    end_offset: int | None = Field(None, alias="endOffset")


class Comment(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    key: str | None = None
    login: str | None = None
    html_text: str | None = Field(None, alias="htmlText")
    markdown: str | None = None
    updatable: bool | None = None
    created_at: str | None = Field(None, alias="createdAt")


class Location(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    text_range: TextRange | None = Field(None, alias="textRange")
    msg: str | None = None


class Flow(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    locations: list[Location] | None = None


class Impact(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    software_quality: str | None = Field(None, alias="softwareQuality")
    severity: str | None = None


class Issue(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    key: str | None = None
    component: str | None = None
    project: str | None = None
    rule: str | None = None
    issue_status: str | None = Field(None, alias="issueStatus")
    status: str | None = None
    resolution: str | None = None
    severity: str | None = None
    message: str | None = None
    line: int | None = None
    hash: str | None = None
    author: str | None = None
    effort: str | None = None
    creation_date: str | None = Field(None, alias="creationDate")
    update_date: str | None = Field(None, alias="updateDate")
    tags: list[str] | None = None
    type: str | None = None
    comments: list[Comment] | None = None
    attr: dict[str, str] | None = None
    transitions: list[str] | None = None
    actions: list[str] | None = None
    text_range: TextRange | None = Field(None, alias="textRange")
    flows: list[Flow] | None = None
    rule_description_context_key: str | None = Field(None, alias="ruleDescriptionContextKey")
    clean_code_attribute_category: str | None = Field(None, alias="cleanCodeAttributeCategory")
    clean_code_attribute: str | None = Field(None, alias="cleanCodeAttribute")
    impacts: list[Impact] | None = None


class Component(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    key: str | None = None
    enabled: bool | None = None
    qualifier: str | None = None
    name: str | None = None
    long_name: str | None = Field(None, alias="longName")
    path: str | None = None


class Rule(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    key: str | None = None
    name: str | None = None
    status: str | None = None
    lang: str | None = None
    lang_name: str | None = Field(None, alias="langName")


class User(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    login: str | None = None
    name: str | None = None
    active: bool | None = None
    avatar: str | None = None


class SearchResponse(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    paging: Paging | None = None
    issues: list[Issue] | None = None
    components: list[Component] | None = None
    rules: list[Rule] | None = None
    users: list[User] | None = None
