# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""HotspotsApi — async client for the SonarQube Hotspots REST API.

Ported from:
  serverapi/hotspots/HotspotsApi.java
"""
from __future__ import annotations

from urllib.parse import quote

from pydantic import BaseModel, ConfigDict, Field

from sonarqube_mcp.serverapi.helper import ServerApiHelper
from sonarqube_mcp.serverapi.hotspots.responses import SearchResponse, ShowResponse
from sonarqube_mcp.serverapi.url_builder import UrlBuilder

FORM_URL_ENCODED_CONTENT_TYPE = "application/x-www-form-urlencoded"


class SearchParams(BaseModel):
    """Parameters for the ``/api/hotspots/search`` endpoint.

    Mirrors the Java ``HotspotsApi.SearchParams`` record.
    """

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    project_key: str | None = Field(None, alias="projectKey")
    branch: str | None = None
    pull_request: str | None = Field(None, alias="pullRequest")
    files: list[str] | None = None
    hotspots: list[str] | None = None
    status: str | None = None
    resolution: str | None = None
    since_leak_period: bool | None = Field(None, alias="sinceLeakPeriod")
    only_mine: bool | None = Field(None, alias="onlyMine")
    page: int | None = None
    page_size: int | None = Field(None, alias="pageSize")


class HotspotsApi:
    """Async client for ``/api/hotspots/*`` endpoints.

    Ported from ``HotspotsApi.java``.
    """

    SEARCH_PATH = "/api/hotspots/search"
    SHOW_PATH = "/api/hotspots/show"
    CHANGE_STATUS_PATH = "/api/hotspots/change_status"

    def __init__(self, helper: ServerApiHelper) -> None:
        self._helper = helper

    async def search(self, params: SearchParams) -> SearchResponse:
        path = self._build_search_path(params)
        async with await self._helper.get(path) as response:
            return SearchResponse.model_validate_json(response.body_as_string())

    async def show(self, hotspot_key: str) -> ShowResponse:
        path = UrlBuilder(self.SHOW_PATH).add_param("hotspot", hotspot_key).build()
        async with await self._helper.get(path) as response:
            return ShowResponse.model_validate_json(response.body_as_string())

    async def change_status(
        self,
        hotspot_key: str,
        status: str,
        resolution: str | None = None,
        comment: str | None = None,
    ) -> None:
        body = "hotspot=" + _url_encode(hotspot_key) + "&status=" + _url_encode(status)
        if resolution is not None and resolution:
            body += "&resolution=" + _url_encode(resolution)
        if comment is not None and comment:
            body += "&comment=" + _url_encode(comment)
        async with await self._helper.post(self.CHANGE_STATUS_PATH, FORM_URL_ENCODED_CONTENT_TYPE, body):
            pass  # response closed automatically

    @staticmethod
    def _build_search_path(params: SearchParams) -> str:
        builder = (
            UrlBuilder(HotspotsApi.SEARCH_PATH)
            .add_param("projectKey", params.project_key)
            .add_param("branch", params.branch)
            .add_param("pullRequest", params.pull_request)
            .add_param("files", params.files)
            .add_param("hotspots", params.hotspots)
            .add_param("status", params.status)
            .add_param("resolution", params.resolution)
            .add_param("sinceLeakPeriod", params.since_leak_period)
            .add_param("onlyMine", params.only_mine)
            .add_param("p", params.page)
            .add_param("ps", params.page_size)
        )
        return builder.build()


def _url_encode(value: str) -> str:
    return quote(value, safe="")
