# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for Hotspot tools.

Ported from:
  tools/hotspots/SearchSecurityHotspotsToolResponse.java
  tools/hotspots/ShowSecurityHotspotToolResponse.java
  tools/hotspots/ChangeSecurityHotspotStatusToolResponse.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

# ---------------------------------------------------------------------------
# SearchSecurityHotspotsToolResponse DTOs
# ---------------------------------------------------------------------------


class SearchTextRange(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    start_line: int | None = Field(None, alias="startLine")
    end_line: int | None = Field(None, alias="endLine")
    start_offset: int | None = Field(None, alias="startOffset")
    end_offset: int | None = Field(None, alias="endOffset")


class Hotspot(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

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


class SearchPaging(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    page_index: int | None = Field(None, alias="pageIndex")
    page_size: int | None = Field(None, alias="pageSize")
    total: int | None = None


class SearchSecurityHotspotsToolResponse(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    hotspots: list[Hotspot]
    paging: SearchPaging


# ---------------------------------------------------------------------------
# ShowSecurityHotspotToolResponse DTOs
# ---------------------------------------------------------------------------


class ShowTextRange(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    start_line: int | None = Field(None, alias="startLine")
    end_line: int | None = Field(None, alias="endLine")
    start_offset: int | None = Field(None, alias="startOffset")
    end_offset: int | None = Field(None, alias="endOffset")


class ShowLocation(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    component: str | None = None
    text_range: ShowTextRange | None = Field(None, alias="textRange")
    msg: str | None = None


class ShowFlow(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    locations: list[ShowLocation]


class ShowComment(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    key: str | None = None
    login: str | None = None
    html_text: str | None = Field(None, alias="htmlText")
    markdown: str | None = None
    updatable: bool = False
    created_at: str | None = Field(None, alias="createdAt")


class ShowRule(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    key: str | None = None
    name: str | None = None
    security_category: str | None = Field(None, alias="securityCategory")
    vulnerability_probability: str | None = Field(None, alias="vulnerabilityProbability")
    risk_description: str | None = Field(None, alias="riskDescription")
    vulnerability_description: str | None = Field(None, alias="vulnerabilityDescription")
    fix_recommendations: str | None = Field(None, alias="fixRecommendations")


class ShowSecurityHotspotToolResponse(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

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
    text_range: ShowTextRange | None = Field(None, alias="textRange")
    flows: list[ShowFlow]
    comments: list[ShowComment]
    rule: ShowRule | None = None
    can_change_status: bool = Field(False, alias="canChangeStatus")


# ---------------------------------------------------------------------------
# ChangeSecurityHotspotStatusToolResponse DTO
# ---------------------------------------------------------------------------


class ChangeSecurityHotspotStatusToolResponse(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    success: bool
    message: str
    hotspot_key: str = Field(alias="hotspotKey")
    new_status: str = Field(alias="newStatus")
    new_resolution: str | None = Field(None, alias="newResolution")
