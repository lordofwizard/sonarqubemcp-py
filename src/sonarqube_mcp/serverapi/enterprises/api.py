# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""EnterprisesApi — async client for the SonarQube Enterprises REST API.

Ported from:
  serverapi/enterprises/EnterprisesApi.java
"""
from __future__ import annotations

import json

from sonarqube_mcp.serverapi.enterprises.responses import Enterprise, ListResponse, PortfoliosResponse
from sonarqube_mcp.serverapi.helper import ServerApiHelper
from sonarqube_mcp.serverapi.url_builder import UrlBuilder


class EnterprisesApi:
    """Async client for ``/enterprises/*`` endpoints (API subdomain).

    Ported from ``EnterprisesApi.java``.
    """

    ENTERPRISES_PATH = "/enterprises/enterprises"
    PORTFOLIOS_PATH = "/enterprises/portfolios"

    def __init__(self, helper: ServerApiHelper) -> None:
        self._helper = helper

    async def list_enterprises(self, enterprise_key: str | None = None) -> ListResponse:
        """List enterprises.

        The API returns a direct JSON array (not wrapped in an object);
        we wrap it in ``ListResponse`` for consistency.
        """
        path = _build_enterprises_path(enterprise_key)
        async with await self._helper.get_api_subdomain(path) as response:
            raw = response.body_as_string()
            # The API returns a bare JSON array — parse each item individually.
            items = json.loads(raw)
            enterprises = [Enterprise.model_validate(item) for item in items]
            return ListResponse(enterprises=enterprises)

    async def list_portfolios(
        self,
        enterprise_id: str | None = None,
        query: str | None = None,
        favorite: bool | None = None,
        draft: bool | None = None,
        page_index: int | None = None,
        page_size: int | None = None,
    ) -> PortfoliosResponse:
        path = _build_portfolios_path(enterprise_id, query, favorite, draft, page_index, page_size)
        async with await self._helper.get_api_subdomain(path) as response:
            return PortfoliosResponse.model_validate_json(response.body_as_string())


def _build_enterprises_path(enterprise_key: str | None) -> str:
    return (
        UrlBuilder(EnterprisesApi.ENTERPRISES_PATH)
        .add_param("enterpriseKey", enterprise_key)
        .build()
    )


def _build_portfolios_path(
    enterprise_id: str | None,
    query: str | None,
    favorite: bool | None,
    draft: bool | None,
    page_index: int | None,
    page_size: int | None,
) -> str:
    return (
        UrlBuilder(EnterprisesApi.PORTFOLIOS_PATH)
        .add_param("enterpriseId", enterprise_id)
        .add_param("q", query)
        .add_param("favorite", favorite)
        .add_param("draft", draft)
        .add_param("pageIndex", page_index)
        .add_param("pageSize", page_size)
        .build()
    )
