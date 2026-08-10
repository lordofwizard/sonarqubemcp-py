# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for duplications tools.

Ported from:
  tools/duplications/GetDuplicationsToolResponse.java
  tools/duplications/SearchDuplicatedFilesToolResponse.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

# ---------------------------------------------------------------------------
# GetDuplicationsToolResponse
# ---------------------------------------------------------------------------


class GetDuplicationsToolResponseBlock(BaseModel):
    """A single code block involved in a duplication."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    from_: int = Field(alias="from", description="Starting line number")
    size: int = Field(description="Number of lines")
    fileName: str = Field(description="File name")
    fileKey: str = Field(description="File key")


class GetDuplicationsToolResponseDuplication(BaseModel):
    """A duplication group."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    blocks: list[GetDuplicationsToolResponseBlock] = Field(
        description="List of code blocks involved in this duplication"
    )


class GetDuplicationsToolResponseFileInfo(BaseModel):
    """Metadata for a file referenced in the duplications response."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    key: str = Field(description="File key")
    name: str = Field(description="File name")


class GetDuplicationsToolResponse(BaseModel):
    """Response for get_duplications tool."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    duplications: list[GetDuplicationsToolResponseDuplication] = Field(
        description="List of duplication groups found"
    )
    files: list[GetDuplicationsToolResponseFileInfo] = Field(
        description="Map of file references to file information"
    )


# ---------------------------------------------------------------------------
# SearchDuplicatedFilesToolResponse
# ---------------------------------------------------------------------------


class SearchDuplicatedFilesToolResponseDuplicatedFile(BaseModel):
    """A file with duplication metrics."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    key: str = Field(description="File key")
    name: str = Field(description="File name")
    path: str | None = Field(None, description="File path")
    duplicatedLines: int | None = Field(None, description="Number of duplicated lines")
    duplicatedBlocks: int | None = Field(None, description="Number of duplicated blocks")
    duplicatedLinesDensity: str | None = Field(
        None, description="Duplication density percentage"
    )


class SearchDuplicatedFilesToolResponsePaging(BaseModel):
    """Pagination information."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    pageIndex: int = Field(description="Current page number")
    pageSize: int = Field(description="Number of results per page")
    total: int = Field(description="Total number of duplicated files")


class SearchDuplicatedFilesToolResponseSummary(BaseModel):
    """Summary of duplication metrics."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    totalDuplicatedLines: int | None = Field(
        None, description="Total duplicated lines in the project"
    )
    totalDuplicatedBlocks: int | None = Field(
        None, description="Total duplicated blocks in the project"
    )
    overallDuplicationDensity: str | None = Field(
        None, description="Overall duplication density percentage"
    )


class SearchDuplicatedFilesToolResponse(BaseModel):
    """Response for search_duplicated_files tool."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    files: list[SearchDuplicatedFilesToolResponseDuplicatedFile] = Field(
        description="List of files with duplications, sorted by most duplicated first"
    )
    paging: SearchDuplicatedFilesToolResponsePaging = Field(
        description="Pagination information"
    )
    summary: SearchDuplicatedFilesToolResponseSummary | None = Field(
        None, description="Summary of duplication metrics"
    )
