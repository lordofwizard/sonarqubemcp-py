# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""GetComponentMeasuresTool.

Ported from:
  tools/measures/GetComponentMeasuresTool.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.measures.responses import ComponentMeasuresResponse
from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.branch_pr_context import BranchPullRequestContext
from sonarqube_mcp.tools.measures.responses import (
    GetComponentMeasuresToolResponse,
    GetComponentMeasuresToolResponseComponent,
    GetComponentMeasuresToolResponseMeasure,
    GetComponentMeasuresToolResponseMetric,
)
from sonarqube_mcp.tools.parameters import PROJECT_KEY
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder


class GetComponentMeasuresTool(Tool):
    """Get SonarQube measures for a project."""

    TOOL_NAME: str = "get_component_measures"
    PROJECT_KEY_PROPERTY: str = PROJECT_KEY
    BRANCH_PROPERTY: str = BranchPullRequestContext.BRANCH_PROPERTY
    METRIC_KEYS_PROPERTY: str = "metricKeys"
    PULL_REQUEST_PROPERTY: str = BranchPullRequestContext.PULL_REQUEST_PROPERTY

    def __init__(
        self,
        server_api_provider: ServerApiProvider,
        configured_project_key: str | None = None,
    ) -> None:
        definition = (
            SchemaToolBuilder.for_output(GetComponentMeasuresToolResponse)
            .set_name(self.TOOL_NAME)
            .set_title("Get SonarQube Project Measures")
            .set_description(
                "Get SonarQube measures for a project, such as ncloc, complexity, violations, coverage, etc."
            )
            .add_project_key_property(self.PROJECT_KEY_PROPERTY, configured_project_key)
            .add_branch_and_pull_request_properties()
            .add_array_property(
                self.METRIC_KEYS_PROPERTY,
                "string",
                "The metric keys to retrieve (e.g. ncloc, complexity, violations, coverage)",
            )
            .set_read_only_hint()
            .build()
        )
        super().__init__(definition, ToolCategory.MEASURES)
        self._server_api_provider = server_api_provider
        self._configured_project_key = configured_project_key

    async def execute(self, arguments: _Arguments) -> _Result:
        component = arguments.get_project_key_with_fallback(
            self.PROJECT_KEY_PROPERTY, self._configured_project_key
        )
        branch_pull_request = BranchPullRequestContext.from_arguments(arguments)
        metric_keys = arguments.get_optional_string_list(self.METRIC_KEYS_PROPERTY)

        validation_error = branch_pull_request.validation_error()
        if validation_error is not None:
            return validation_error

        server_api = await self._server_api_provider.get()
        response = await server_api.measures_api().get_component_measures(
            component=component,
            branch=branch_pull_request.branch,
            metric_keys=metric_keys,
            pull_request=branch_pull_request.pull_request,
        )
        tool_response = _build_structured_content(response)
        return _Result.success(tool_response)


def _build_structured_content(
    response: ComponentMeasuresResponse,
) -> GetComponentMeasuresToolResponse:
    comp = response.component

    if comp is None:
        empty_component = GetComponentMeasuresToolResponseComponent(
            key="", name="", qualifier="",
            description=None, language=None, path=None,
        )
        return GetComponentMeasuresToolResponse(
            component=empty_component, measures=[], metrics=None
        )

    component_response = GetComponentMeasuresToolResponseComponent(
        key=comp.key,
        name=comp.name,
        qualifier=comp.qualifier or "",
        description=comp.description,
        language=comp.language,
        path=comp.path,
    )

    measures = (
        [
            GetComponentMeasuresToolResponseMeasure(metric=m.metric, value=m.value)
            for m in comp.measures
        ]
        if comp.measures is not None
        else []
    )

    metrics: list[GetComponentMeasuresToolResponseMetric] | None = None
    if response.metrics is not None:
        metrics = [
            GetComponentMeasuresToolResponseMetric(
                key=m.key,
                name=m.name,
                description=m.description or "",
                domain=m.domain or "",
                type=m.type or "",
                hidden=m.hidden or False,
                custom=m.custom or False,
            )
            for m in response.metrics
        ]

    return GetComponentMeasuresToolResponse(
        component=component_response,
        measures=measures,
        metrics=metrics,
    )
