# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for Rules tools.

Ported from:
  tools/rules/ShowRuleToolResponse.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class Impact(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    software_quality: str | None = Field(None, alias="softwareQuality")
    severity: str | None = None


class DescriptionSection(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    content: str | None = None


class ShowRuleToolResponse(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    key: str | None = None
    name: str | None = None
    severity: str | None = None
    type: str | None = None
    lang: str | None = None
    lang_name: str | None = Field(default=None, alias="langName")
    html_desc: str | None = Field(default=None, alias="htmlDesc")
    impacts: list[Impact] | None = None
    description_sections: list[DescriptionSection] | None = Field(default=None, alias="descriptionSections")
