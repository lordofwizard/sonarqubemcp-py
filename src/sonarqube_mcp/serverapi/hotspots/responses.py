# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for the Hotspots REST API.

Ported from:
  serverapi/hotspots/response/SearchResponse.java
  serverapi/hotspots/response/ShowResponse.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

# ---------------------------------------------------------------------------
# SearchResponse DTOs
# ---------------------------------------------------------------------------


class SearchPaging(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    page_index: int | None = Field(None, alias="pageIndex")
    page_size: int | None = Field(None, alias="pageSize")
    total: int | None = None


class SearchTextRange(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    start_line: int | None = Field(None, alias="startLine")
    end_line: int | None = Field(None, alias="endLine")
    start_offset: int | None = Field(None, alias="startOffset")
    end_offset: int | None = Field(None, alias="endOffset")


class SearchLocation(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    component: str | None = None
    text_range: SearchTextRange | None = Field(None, alias="textRange")
    msg: str | None = None


class SearchFlow(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    locations: list[SearchLocation] | None = None


class Hotspot(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    key: str | None = None
    component: str | None = None
    project: str | None = None
    security_category: str | None = Field(None, alias="securityCategory")
    vulnerability_probability: str | None = Field(None, alias="vulnerabilityProbability")
    status: str | None = None
    resolution: str | None = None
    line: int | None = None
    message: str | None = None
    assignee: str | None = None
    author: str | None = None
    creation_date: str | None = Field(None, alias="creationDate")
    update_date: str | None = Field(None, alias="updateDate")
    text_range: SearchTextRange | None = Field(None, alias="textRange")
    rule_key: str | None = Field(None, alias="ruleKey")
    flows: list[SearchFlow] | None = None


class SearchComponent(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    organization: str | None = None
    key: str | None = None
    qualifier: str | None = None
    name: str | None = None
    long_name: str | None = Field(None, alias="longName")
    path: str | None = None


class SearchResponse(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    paging: SearchPaging | None = None
    hotspots: list[Hotspot] | None = None
    components: list[SearchComponent] | None = None


# ---------------------------------------------------------------------------
# ShowResponse DTOs
# ---------------------------------------------------------------------------


class ShowComponent(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    organization: str | None = None
    key: str | None = None
    qualifier: str | None = None
    name: str | None = None
    long_name: str | None = Field(None, alias="longName")
    path: str | None = None


class ShowProject(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    organization: str | None = None
    key: str | None = None
    qualifier: str | None = None
    name: str | None = None
    long_name: str | None = Field(None, alias="longName")


class ShowTextRange(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    start_line: int | None = Field(None, alias="startLine")
    end_line: int | None = Field(None, alias="endLine")
    start_offset: int | None = Field(None, alias="startOffset")
    end_offset: int | None = Field(None, alias="endOffset")


class ShowLocation(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    component: str | None = None
    text_range: ShowTextRange | None = Field(None, alias="textRange")
    msg: str | None = None


class ShowFlow(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    locations: list[ShowLocation] | None = None


class ShowComment(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    key: str | None = None
    login: str | None = None
    html_text: str | None = Field(None, alias="htmlText")
    markdown: str | None = None
    updatable: bool | None = None
    created_at: str | None = Field(None, alias="createdAt")


class Diff(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    key: str | None = None
    old_value: str | None = Field(None, alias="oldValue")
    new_value: str | None = Field(None, alias="newValue")


class ChangelogEntry(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    user: str | None = None
    user_name: str | None = Field(None, alias="userName")
    creation_date: str | None = Field(None, alias="creationDate")
    diffs: list[Diff] | None = None
    is_user_active: bool | None = Field(None, alias="isUserActive")
    avatar: str | None = None


class ShowUser(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    login: str | None = None
    name: str | None = None
    active: bool | None = None


class ShowRule(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    key: str | None = None
    name: str | None = None
    security_category: str | None = Field(None, alias="securityCategory")
    vulnerability_probability: str | None = Field(None, alias="vulnerabilityProbability")
    risk_description: str | None = Field(None, alias="riskDescription")
    vulnerability_description: str | None = Field(None, alias="vulnerabilityDescription")
    fix_recommendations: str | None = Field(None, alias="fixRecommendations")


class ShowResponse(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    key: str | None = None
    component: ShowComponent | None = None
    project: ShowProject | None = None
    security_category: str | None = Field(None, alias="securityCategory")
    vulnerability_probability: str | None = Field(None, alias="vulnerabilityProbability")
    status: str | None = None
    resolution: str | None = None
    line: int | None = None
    message: str | None = None
    assignee: str | None = None
    author: str | None = None
    creation_date: str | None = Field(None, alias="creationDate")
    update_date: str | None = Field(None, alias="updateDate")
    text_range: ShowTextRange | None = Field(None, alias="textRange")
    flows: list[ShowFlow] | None = None
    comments: list[ShowComment] | None = None
    changelog: list[ChangelogEntry] | None = None
    users: list[ShowUser] | None = None
    rule: ShowRule | None = None
    can_change_status: bool | None = Field(None, alias="canChangeStatus")
