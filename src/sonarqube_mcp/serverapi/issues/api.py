# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""IssuesApi — async client for the SonarQube Issues REST API.

Ported from:
  serverapi/issues/IssuesApi.java
  serverapi/issues/Transition.java
"""
from __future__ import annotations

import enum
from urllib.parse import quote

from pydantic import BaseModel, ConfigDict, Field

from sonarqube_mcp.serverapi.helper import ServerApiHelper
from sonarqube_mcp.serverapi.issues.responses import SearchResponse
from sonarqube_mcp.serverapi.url_builder import UrlBuilder

FORM_URL_ENCODED_CONTENT_TYPE = "application/x-www-form-urlencoded"


class Transition(enum.Enum):
    """Mirrors ``Transition.java`` — valid issue transition values."""

    ACCEPT = "accept"
    FALSE_POSITIVE = "falsepositive"
    REOPEN = "reopen"

    @classmethod
    def from_status(cls, status: str) -> Transition | None:
        for member in cls:
            if member.value == status:
                return member
        return None

    def get_status(self) -> str:
        return self.value


class SearchParams(BaseModel):
    """Parameters for the ``/api/issues/search`` endpoint.

    Mirrors the Java ``IssuesApi.SearchParams`` record.
    """

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    projects: list[str] | None = None
    branch: str | None = None
    files: list[str] | None = None
    pull_request: str | None = Field(None, alias="pullRequest")
    severities: list[str] | None = None
    impact_software_qualities: list[str] | None = Field(None, alias="impactSoftwareQualities")
    issue_statuses: list[str] | None = Field(None, alias="issueStatuses")
    issue_keys: list[str] | None = Field(None, alias="issueKeys")
    page: int | None = None
    page_size: int | None = Field(None, alias="pageSize")


class IssuesApi:
    """Async client for ``/api/issues/*`` endpoints.

    Ported from ``IssuesApi.java``.
    """

    SEARCH_PATH = "/api/issues/search"

    def __init__(self, helper: ServerApiHelper) -> None:
        self._helper = helper

    async def search(self, params: SearchParams) -> SearchResponse:
        path = self._build_issue_search_path(params)
        async with await self._helper.get(path) as response:
            return SearchResponse.model_validate_json(response.body_as_string())

    async def do_transition(self, issue_key: str, transition: Transition) -> None:
        body = "issue=" + _url_encode(issue_key) + "&transition=" + _url_encode(transition.get_status())
        async with await self._helper.post("/api/issues/do_transition", FORM_URL_ENCODED_CONTENT_TYPE, body):
            pass  # response closed automatically

    @staticmethod
    def _merged_components(
        projects: list[str] | None,
        files: list[str] | None,
    ) -> list[str] | None:
        if projects is None and files is None:
            return None
        merged: list[str] = []
        if projects is not None:
            merged.extend(projects)
        if files is not None:
            merged.extend(files)
        return merged

    def _build_issue_search_path(self, params: SearchParams) -> str:
        components_param_name = "componentKeys" if self._helper.is_sonarqube_cloud() else "components"
        builder = (
            UrlBuilder(self.SEARCH_PATH)
            .add_param(components_param_name, self._merged_components(params.projects, params.files))
            .add_param("branch", params.branch)
            .add_param("pullRequest", params.pull_request)
            .add_param("impactSeverities", params.severities)
            .add_param("impactSoftwareQualities", params.impact_software_qualities)
            .add_param("issueStatuses", params.issue_statuses)
            .add_param("issues", params.issue_keys)
            .add_param("p", params.page)
            .add_param("ps", params.page_size)
            .add_param("organization", self._helper.organization)
        )
        return builder.build()


def _url_encode(value: str) -> str:
    return quote(value, safe="")
