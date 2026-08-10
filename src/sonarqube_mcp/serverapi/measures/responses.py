# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for the SonarQube Measures REST API.

Ported from:
  serverapi/measures/response/ComponentMeasuresResponse.java
  serverapi/measures/response/ComponentTreeResponse.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

# ---------------------------------------------------------------------------
# ComponentMeasuresResponse
# ---------------------------------------------------------------------------


class MeasurePeriod(BaseModel):
    """A period value within a measure."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    index: int
    value: str


class Measure(BaseModel):
    """A single measure on a component."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    metric: str
    value: str | None = None
    periods: list[MeasurePeriod] | None = None


class ComponentMeasure(BaseModel):
    """A component with its measures (used in ComponentMeasuresResponse)."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    key: str
    name: str
    description: str | None = None
    qualifier: str | None = None
    language: str | None = None
    path: str | None = None
    measures: list[Measure] | None = None


class Metric(BaseModel):
    """Metric metadata returned alongside measures."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    key: str
    name: str
    description: str | None = None
    domain: str | None = None
    type: str | None = None
    higher_values_are_better: bool | None = Field(None, alias="higherValuesAreBetter")
    qualitative: bool | None = None
    hidden: bool | None = None
    custom: bool | None = None


class Period(BaseModel):
    """A period descriptor in the component measures response."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    index: int
    mode: str | None = None
    date: str | None = None
    parameter: str | None = None


class ComponentMeasuresResponse(BaseModel):
    """Response from ``GET /api/measures/component``."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    component: ComponentMeasure
    metrics: list[Metric] | None = None
    periods: list[Period] | None = None


# ---------------------------------------------------------------------------
# ComponentTreeResponse
# ---------------------------------------------------------------------------


class TreeMeasure(BaseModel):
    """A measure entry within a component tree response."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    metric: str
    value: str | None = None
    best_value: bool | None = Field(None, alias="bestValue")


class BaseComponent(BaseModel):
    """The root component of a component tree response."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    key: str
    name: str
    qualifier: str
    description: str | None = None


class TreeComponent(BaseModel):
    """A child component in the component tree response."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    key: str
    name: str
    qualifier: str
    path: str | None = None
    language: str | None = None
    measures: list[TreeMeasure] | None = None


class Paging(BaseModel):
    """Pagination info in the component tree response."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    page_index: int = Field(alias="pageIndex")
    page_size: int = Field(alias="pageSize")
    total: int


class ComponentTreeResponse(BaseModel):
    """Response from ``GET /api/measures/component_tree``."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    base_component: BaseComponent | None = Field(None, alias="baseComponent")
    components: list[TreeComponent]
    paging: Paging
