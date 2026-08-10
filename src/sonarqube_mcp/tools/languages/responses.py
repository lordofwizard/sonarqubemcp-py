# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for languages tools.

Ported from:
  tools/languages/ListLanguagesToolResponse.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class ListLanguagesToolResponseLanguage(BaseModel):
    """A single supported programming language."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    key: str = Field(description="Language key identifier")
    name: str = Field(description="Human-readable language name")


class ListLanguagesToolResponse(BaseModel):
    """Response for list_languages tool."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    languages: list[ListLanguagesToolResponseLanguage] = Field(
        description="List of supported programming languages"
    )
