# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""AnalyticsEnvelope — Gessie-compatible event envelope.

Ported from analytics/AnalyticsEnvelope.java.
"""
from __future__ import annotations

from typing import Any, ClassVar

from pydantic import BaseModel, ConfigDict, Field


class _Source(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    domain: str


class _Metadata(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    event_id: str = Field(alias="event_id")
    source: _Source
    event_type: str = Field(alias="event_type")
    event_timestamp: str = Field(alias="event_timestamp")
    event_version: str = Field(alias="event_version")


class AnalyticsEnvelope(BaseModel):
    """Gessie-compatible envelope wrapping every analytics event.

    Mirrors Java ``AnalyticsEnvelope`` record with nested ``Metadata`` and
    ``Source`` records.
    """

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    metadata: _Metadata
    event_payload: Any = Field(alias="event_payload")

    # Expose nested types as class attributes for callers that construct them.
    Metadata: ClassVar[type[_Metadata]] = _Metadata
    Source: ClassVar[type[_Source]] = _Source


__all__ = ["AnalyticsEnvelope"]
