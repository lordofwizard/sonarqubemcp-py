# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for the agentic readiness tool category.

Ported from:
  tools/agenticreadiness/StartAgenticReadinessAssessmentToolResponse.java
  tools/agenticreadiness/GetAgenticReadinessAssessmentToolResponse.java
  tools/agenticreadiness/ListAgenticReadinessAssessmentsToolResponse.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class StartAgenticReadinessAssessmentToolResponse(BaseModel):
    """Structured response for StartAgenticReadinessAssessmentTool.

    A freshly started assessment is returned with status PENDING; poll
    ``get_agentic_readiness_assessment`` for the full result.
    """

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    assessment_id: str = Field(
        alias="assessmentId",
        description="Unique identifier of the assessment, used to poll for its result",
    )
    status: str = Field(
        description="Lifecycle status: PENDING, IN_PROGRESS, COMPLETED, FAILED or INTERRUPTED",
    )
    branch: str | None = Field(
        None,
        description="Branch the assessment runs against, if any",
    )
    overall_level: str | None = Field(
        None,
        alias="overallLevel",
        description="Overall readiness level once available (L1-L5)",
    )
    created_at: str | None = Field(
        None,
        alias="createdAt",
        description="Creation timestamp of the assessment",
    )


class Evidence(BaseModel):
    """Evidence item supporting a sub-signal's level."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    text: str = Field(description="Description of the evidence item")
    type: str = Field(description="Evidence type, e.g. blocker or positive")


class SubSignal(BaseModel):
    """Sub-signal evaluated within a pillar."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    name: str = Field(description="Sub-signal name, e.g. readme")
    level: str = Field(description="Readiness level for this sub-signal (L1-L5)")
    evidence: list[Evidence] = Field(
        default_factory=list,
        description="Evidence items supporting this sub-signal's level",
    )


class Pillar(BaseModel):
    """Per-pillar breakdown of an agentic readiness assessment."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    name: str = Field(description="Pillar name, e.g. Documentation & Context")
    number: int = Field(description="1-based pillar number")
    level: str | None = Field(None, description="Readiness level for this pillar (L1-L5)")
    actions: list[str] | None = Field(
        None,
        description="Recommended improvements for this pillar",
    )
    sub_signals: list[SubSignal] | None = Field(
        None,
        alias="subSignals",
        description="Sub-signals evaluated within this pillar",
    )


class GetAgenticReadinessAssessmentToolResponse(BaseModel):
    """Structured response for GetAgenticReadinessAssessmentTool.

    Internal identifiers (assessment/pillar UUIDs, project id, timestamps) are
    intentionally omitted to keep the agent's context focused on actionable signals.
    """

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    assessment_id: str = Field(
        alias="assessmentId",
        description="Unique identifier of the assessment",
    )
    status: str = Field(
        description="Lifecycle status: PENDING, IN_PROGRESS, COMPLETED, FAILED or INTERRUPTED",
    )
    branch: str | None = Field(None, description="Branch the assessment ran against, if any")
    overall_level: str | None = Field(
        None,
        alias="overallLevel",
        description="Overall readiness level from L1 (pre-agentic) to L5 (agent-native)",
    )
    message: str | None = Field(
        None,
        description="Human-readable summary of the overall result",
    )
    error: str | None = Field(None, description="Error message when the assessment failed")
    pillars: list[Pillar] | None = Field(
        None,
        description="Per-pillar breakdown of the assessment",
    )


class AssessmentSummary(BaseModel):
    """Lightweight assessment summary used in list responses."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    assessment_id: str = Field(
        alias="assessmentId",
        description="Unique identifier of the assessment",
    )
    status: str = Field(
        description="Lifecycle status: PENDING, IN_PROGRESS, COMPLETED, FAILED or INTERRUPTED",
    )
    branch: str | None = Field(None, description="Branch the assessment ran against, if any")
    overall_level: str | None = Field(
        None,
        alias="overallLevel",
        description="Overall readiness level when available (L1-L5)",
    )
    created_at: str | None = Field(
        None,
        alias="createdAt",
        description="Creation timestamp of the assessment",
    )


class ListAgenticReadinessAssessmentsToolResponse(BaseModel):
    """Structured response for ListAgenticReadinessAssessmentsTool.

    Each entry is a lightweight summary; use ``get_agentic_readiness_assessment``
    for the full pillar-level detail.
    """

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    assessments: list[AssessmentSummary] = Field(
        default_factory=list,
        description="Assessment summaries, ordered newest first",
    )
