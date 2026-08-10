# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for the SonarQube Quality Gates REST API.

Ported from:
  serverapi/qualitygates/response/ListResponse.java
  serverapi/qualitygates/response/ProjectStatusResponse.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class QualityGateCondition(BaseModel):
    """Condition within a quality gate definition."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    id: int
    metric: str
    op: str
    error: int


class QualityGateActions(BaseModel):
    """Available actions on a quality gate."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    rename: bool
    set_as_default: bool = Field(alias="setAsDefault")
    copy_: bool = Field(alias="copy")
    associate_projects: bool = Field(alias="associateProjects")
    delete: bool
    manage_conditions: bool = Field(alias="manageConditions")


class QualityGate(BaseModel):
    """A single quality gate in the list response."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    name: str
    is_default: bool = Field(alias="isDefault")
    is_built_in: bool = Field(alias="isBuiltIn")
    actions: QualityGateActions
    # SQ:S only fields
    id: int | None = None
    conditions: list[QualityGateCondition] | None = None
    # SQ:C only fields
    cayc_status: str | None = Field(None, alias="caycStatus")
    has_standard_conditions: bool | None = Field(None, alias="hasStandardConditions")
    has_mqr_conditions: bool | None = Field(None, alias="hasMQRConditions")
    is_ai_code_supported: bool | None = Field(None, alias="isAiCodeSupported")


class ListResponse(BaseModel):
    """Response from ``GET /api/qualitygates/list``."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    qualitygates: list[QualityGate]
    default_id: int
    actions: QualityGateActions


class ProjectStatusCondition(BaseModel):
    """A single condition result in the project quality gate status."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    status: str
    metric_key: str = Field(alias="metricKey")
    comparator: str
    period_index: int = Field(alias="periodIndex")
    error_threshold: str = Field(alias="errorThreshold")
    actual_value: str = Field(alias="actualValue")


class ProjectStatus(BaseModel):
    """The project quality gate status detail."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    status: str
    ignored_conditions: bool = Field(alias="ignoredConditions")
    conditions: list[ProjectStatusCondition]


class ProjectStatusResponse(BaseModel):
    """Response from ``GET /api/qualitygates/project_status``."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    project_status: ProjectStatus = Field(alias="projectStatus")
