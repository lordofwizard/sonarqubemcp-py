# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""AgenticReadinessApi and WasFeatureFlagsApi — async clients for the agentic readiness REST APIs.

Ported from:
  serverapi/agenticreadiness/AgenticReadinessApi.java
  serverapi/agenticreadiness/WasFeatureFlagsApi.java
"""
from __future__ import annotations

import json

from pydantic import BaseModel, ConfigDict, Field

from sonarqube_mcp.serverapi.helper import ServerApiHelper
from sonarqube_mcp.serverapi.url_builder import UrlBuilder

_JSON_CONTENT_TYPE = "application/json"

# ---------------------------------------------------------------------------
# Response DTOs
# ---------------------------------------------------------------------------


class AssessmentResult(BaseModel):
    """Overall result of an agentic readiness assessment."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    overall_level: str = Field(alias="overallLevel")
    message: str | None = None


class EvidenceItem(BaseModel):
    """A single evidence item within a sub-signal."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    text: str
    type: str


class SubSignal(BaseModel):
    """Sub-signal detail within a pillar execution."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    level: str
    evidence: list[EvidenceItem] = Field(default_factory=list)


class Action(BaseModel):
    """A recommended action within a pillar execution."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    text: str


class PillarExecution(BaseModel):
    """Execution details for a single pillar of an assessment."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    id: str
    pillar_id: str = Field(alias="pillarId")
    pillar_name: str = Field(alias="pillarName")
    pillar_number: int = Field(alias="pillarNumber")
    status: str
    level: str | None = None
    message: str | None = None
    sub_signals: dict[str, SubSignal] | None = Field(None, alias="subSignals")
    actions: list[Action] | None = None
    error: str | None = None


class AssessmentResponse(BaseModel):
    """Response DTO for a single agentic readiness assessment."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    id: str
    project_id: str = Field(alias="projectId")
    created_at: str = Field(alias="createdAt")
    updated_at: str | None = Field(None, alias="updatedAt")
    status: str
    result: AssessmentResult | None = None
    branch: str | None = None
    error: str | None = None
    pillar_executions: list[PillarExecution] | None = Field(None, alias="pillarExecutions")


class _AssessmentsListResponse(BaseModel):
    """Internal wrapper for paginated assessments list."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    assessments: list[AssessmentResponse] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# API classes
# ---------------------------------------------------------------------------


class AgenticReadinessApi:
    """Async client for the agentic readiness assessment endpoints."""

    ASSESSMENTS_PATH = "/was-experiments/agentic-readiness-assessments"

    def __init__(self, helper: ServerApiHelper) -> None:
        self._helper = helper

    async def create_assessment(self, project_id: str, branch: str | None = None) -> AssessmentResponse:
        """Create a new agentic readiness assessment for the given project."""
        body_dict: dict[str, str] = {"projectId": project_id}
        if branch is not None:
            body_dict["branch"] = branch
        body = json.dumps(body_dict)
        response = await self._helper.post_api_subdomain(
            self.ASSESSMENTS_PATH, _JSON_CONTENT_TYPE, body
        )
        return AssessmentResponse.model_validate_json(response.body_as_string())

    async def get_assessment(self, assessment_id: str) -> AssessmentResponse:
        """Fetch a single assessment by its ID."""
        path = self.ASSESSMENTS_PATH + "/" + assessment_id
        response = await self._helper.get_api_subdomain(path)
        return AssessmentResponse.model_validate_json(response.body_as_string())

    async def list_assessments(
        self,
        project_id: str,
        branch: str | None = None,
        page_index: int | None = None,
        page_size: int | None = None,
    ) -> list[AssessmentResponse]:
        """List assessments for a project, optionally filtered by branch."""
        path = (
            UrlBuilder(self.ASSESSMENTS_PATH)
            .add_param("projectId", project_id)
            .add_param("branch", branch)
            .add_param("pageIndex", page_index)
            .add_param("pageSize", page_size)
            .build()
        )
        response = await self._helper.get_api_subdomain(path)
        return _AssessmentsListResponse.model_validate_json(response.body_as_string()).assessments


class WasFeatureFlagsApi:
    """Async client for the WAS (Workflow Analytics & Standards) feature flags endpoints."""

    FEATURE_FLAGS_PATH = "/was-experiments/feature-flags"
    SARA_FEATURE_FLAG_KEY = "workflow-standards-enable-agentic-readiness-assessment"

    def __init__(self, helper: ServerApiHelper) -> None:
        self._helper = helper

    async def is_agentic_readiness_assessment_enabled(self, organization_id: str) -> bool:
        """Return True if the agentic readiness assessment feature is enabled for the organization."""
        path = (
            UrlBuilder(self.FEATURE_FLAGS_PATH)
            .add_param("organizationId", organization_id)
            .add_param("keys", [self.SARA_FEATURE_FLAG_KEY])
            .build()
        )
        try:
            response = await self._helper.get_api_subdomain(path)
            raw = response.body_as_string()
            if not raw:
                return False
            flags = json.loads(raw)
            if not isinstance(flags, dict):
                return False
            return bool(flags.get(self.SARA_FEATURE_FLAG_KEY))
        except Exception:  # noqa: BLE001
            return False
