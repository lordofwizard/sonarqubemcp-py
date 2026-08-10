# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""GetAgenticReadinessAssessmentTool.

Ported from:
  tools/agenticreadiness/GetAgenticReadinessAssessmentTool.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.agenticreadiness.api import (
    Action,
    AssessmentResponse,
    EvidenceItem,
    PillarExecution,
)
from sonarqube_mcp.serverapi.agenticreadiness.api import (
    SubSignal as ApiSubSignal,
)
from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.tools.agenticreadiness.responses import (
    Evidence,
    GetAgenticReadinessAssessmentToolResponse,
    Pillar,
    SubSignal,
)
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder


class GetAgenticReadinessAssessmentTool(Tool):
    """Retrieve the full result of an agentic readiness assessment."""

    TOOL_NAME: str = "get_agentic_readiness_assessment"

    def __init__(self, server_api_provider: ServerApiProvider) -> None:
        definition = (
            SchemaToolBuilder.for_output(GetAgenticReadinessAssessmentToolResponse)
            .set_name(self.TOOL_NAME)
            .set_title("Get Agentic Readiness Assessment")
            .set_description(
                "Retrieve the result of an agentic readiness assessment. Re-call with the same assessmentId "
                "until status is COMPLETED (or FAILED/INTERRUPTED). When COMPLETED, returns the overall "
                "readiness level and a per-pillar breakdown, each with recommended actions and supporting evidence."
            )
            .add_required_string_property(
                "assessmentId",
                "The assessment ID returned by start_agentic_readiness_assessment.",
            )
            .set_read_only_hint()
            .build()
        )
        super().__init__(definition, ToolCategory.AGENTIC_READINESS)
        self._server_api_provider = server_api_provider

    async def execute(self, arguments: _Arguments) -> _Result:
        assessment_id = arguments.get_string_or_throw("assessmentId")
        api = await self._server_api_provider.get()
        assessment = await api.agentic_readiness_api().get_assessment(assessment_id)
        return _Result.success(_build_structured_content(assessment))


def _build_structured_content(
    response: AssessmentResponse,
) -> GetAgenticReadinessAssessmentToolResponse:
    result = response.result
    return GetAgenticReadinessAssessmentToolResponse(
        assessmentId=response.id,
        status=response.status,
        branch=response.branch,
        overallLevel=result.overall_level if result is not None else None,
        message=result.message if result is not None else None,
        error=response.error,
        pillars=_map_pillars(response.pillar_executions),
    )


def _map_pillars(
    pillar_executions: list[PillarExecution] | None,
) -> list[Pillar] | None:
    if pillar_executions is None:
        return None
    return [_map_pillar(p) for p in pillar_executions]


def _map_pillar(pillar: PillarExecution) -> Pillar:
    return Pillar(
        name=pillar.pillar_name,
        number=pillar.pillar_number,
        level=pillar.level,
        actions=_map_actions(pillar.actions),
        subSignals=_map_sub_signals(pillar.sub_signals),
    )


def _map_actions(actions: list[Action] | None) -> list[str] | None:
    if actions is None:
        return None
    return [a.text for a in actions]


def _map_sub_signals(
    sub_signals: dict[str, ApiSubSignal] | None,
) -> list[SubSignal] | None:
    if sub_signals is None:
        return None
    result: list[SubSignal] = []
    for name, signal in sub_signals.items():
        evidence_items: list[EvidenceItem] = signal.evidence if signal.evidence is not None else []
        evidence = [Evidence(text=e.text, type=e.type) for e in evidence_items]
        result.append(SubSignal(name=name, level=signal.level, evidence=evidence))
    return result
