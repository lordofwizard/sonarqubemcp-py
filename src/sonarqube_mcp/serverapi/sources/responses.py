# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for the SonarQube Sources REST API.

Ported from:
  serverapi/sources/response/ScmResponse.java
  serverapi/sources/response/SourceLinesResponse.java
"""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ScmLine(BaseModel):
    """A single SCM annotation line parsed from the raw array format."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    line_number: int
    author: str
    datetime: str
    revision: str

    @classmethod
    def from_array(cls, array: list[Any]) -> ScmLine:
        """Construct from the raw ``[lineNumber, author, datetime, revision]`` array."""
        return cls(
            line_number=int(array[0]),
            author=str(array[1]),
            datetime=str(array[2]),
            revision=str(array[3]),
        )


class ScmResponse(BaseModel):
    """Response from ``GET /api/sources/scm``.

    The JSON has a ``scm`` key whose value is a list of
    ``[lineNumber, author, datetime, revision]`` arrays.
    """

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    scm: list[list[Any]]

    def get_scm_lines(self) -> list[ScmLine]:
        """Return parsed ``ScmLine`` objects from the raw array payload."""
        return [ScmLine.from_array(entry) for entry in self.scm]


class SourceLine(BaseModel):
    """A single annotated source line."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    line: int
    code: str
    line_hits: int | None = Field(None, alias="lineHits")
    conditions: int | None = None
    covered_conditions: int | None = Field(None, alias="coveredConditions")
    scm_author: str | None = Field(None, alias="scmAuthor")
    scm_date: str | None = Field(None, alias="scmDate")
    scm_revision: str | None = Field(None, alias="scmRevision")
    is_new: bool | None = Field(None, alias="isNew")

    def is_coverable(self) -> bool:
        """Return ``True`` if the line has coverage data."""
        return self.line_hits is not None

    def is_uncovered(self) -> bool:
        """Return ``True`` if the line is coverable but has zero hits."""
        return self.line_hits is not None and self.line_hits == 0

    def has_partial_branch_coverage(self) -> bool:
        """Return ``True`` if the line has partial branch coverage."""
        return (
            self.conditions is not None
            and self.conditions > 0
            and self.covered_conditions is not None
            and self.covered_conditions > 0
            and self.covered_conditions < self.conditions
        )

    def has_no_branch_coverage(self) -> bool:
        """Return ``True`` if the line has no branch coverage at all."""
        return (
            self.conditions is not None
            and self.conditions > 0
            and (self.covered_conditions is None or self.covered_conditions == 0)
        )


class SourceLinesResponse(BaseModel):
    """Response from ``GET /api/sources/lines``."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    sources: list[SourceLine]
