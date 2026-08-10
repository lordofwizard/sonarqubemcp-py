# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""MeasuresApi — async client for the SonarQube Measures REST API.

Ported from:
  serverapi/measures/MeasuresApi.java
  serverapi/measures/ComponentTreeParams.java
"""
from __future__ import annotations

from dataclasses import dataclass

from sonarqube_mcp.serverapi.helper import ServerApiHelper
from sonarqube_mcp.serverapi.measures.responses import ComponentMeasuresResponse, ComponentTreeResponse
from sonarqube_mcp.serverapi.url_builder import UrlBuilder


@dataclass
class ComponentTreeParams:
    """Parameters for the ``/api/measures/component_tree`` endpoint.

    Ported from ``ComponentTreeParams.java`` (a Java record).
    """

    component: str | None = None
    branch: str | None = None
    metric_keys: list[str] | None = None
    pull_request: str | None = None
    qualifiers: str | None = None
    strategy: str | None = None
    sort: str | None = None
    metric_sort: str | None = None
    asc: bool | None = None
    page_index: int | None = None
    page_size: int | None = None
    additional_fields: str | None = None


class MeasuresApi:
    """Async client for ``/api/measures/*`` endpoints."""

    COMPONENT_PATH = "/api/measures/component"
    COMPONENT_TREE_PATH = "/api/measures/component_tree"

    def __init__(self, helper: ServerApiHelper) -> None:
        self._helper = helper

    async def get_component_measures(
        self,
        component: str | None = None,
        branch: str | None = None,
        metric_keys: list[str] | None = None,
        pull_request: str | None = None,
    ) -> ComponentMeasuresResponse:
        path = self._build_path(component, branch, metric_keys, pull_request)
        async with await self._helper.get(path) as response:
            return ComponentMeasuresResponse.model_validate_json(response.body_as_string())

    async def get_component_tree(self, params: ComponentTreeParams) -> ComponentTreeResponse:
        url = (
            UrlBuilder(self.COMPONENT_TREE_PATH)
            .add_param("component", params.component)
            .add_param("branch", params.branch)
            .add_param("metricKeys", params.metric_keys)
            .add_param("pullRequest", params.pull_request)
            .add_param("qualifiers", params.qualifiers)
            .add_param("ps", params.page_size)
            .add_param("p", params.page_index)
            .add_param("strategy", params.strategy)
            .add_param("s", params.sort)
            .add_param("metricSort", params.metric_sort)
            .add_param("asc", params.asc)
            .add_param("additionalFields", params.additional_fields)
            .build()
        )
        async with await self._helper.get(url) as response:
            return ComponentTreeResponse.model_validate_json(response.body_as_string())

    @staticmethod
    def _build_path(
        component: str | None,
        branch: str | None,
        metric_keys: list[str] | None,
        pull_request: str | None,
    ) -> str:
        return (
            UrlBuilder(MeasuresApi.COMPONENT_PATH)
            .add_param("component", component)
            .add_param("branch", branch)
            .add_param("metricKeys", metric_keys)
            .add_param("pullRequest", pull_request)
            .add_param("additionalFields", "metrics")
            .build()
        )
