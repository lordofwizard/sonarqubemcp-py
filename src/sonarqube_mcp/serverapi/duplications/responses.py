# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for the SonarQube Duplications REST API.

Ported from:
  serverapi/duplications/response/DuplicationsResponse.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class Block(BaseModel):
    """A single duplicate block reference."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    from_: int = Field(alias="from")
    size: int
    ref: str = Field(alias="_ref")


class Duplication(BaseModel):
    """A duplication group containing one or more blocks."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    blocks: list[Block]


class FileInfo(BaseModel):
    """Metadata for a file referenced in the duplications response."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    key: str
    name: str | None = None
    project_name: str | None = Field(None, alias="projectName")


class DuplicationsResponse(BaseModel):
    """Response from ``GET /api/duplications/show``."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    duplications: list[Duplication]
    files: dict[str, FileInfo]
