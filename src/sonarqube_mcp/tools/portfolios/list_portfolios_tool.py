# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""ListPortfoliosTool.

Ported from:
  tools/portfolios/ListPortfoliosTool.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.enterprises.responses import PortfoliosResponse
from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.serverapi.views.responses import SearchResponse
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.parameters import PAGE_INDEX, PAGE_SIZE
from sonarqube_mcp.tools.portfolios.responses import (
    CloudPortfolio,
    ListPortfoliosPaging,
    ListPortfoliosToolResponse,
    ServerPortfolio,
)
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder


class ListPortfoliosTool(Tool):
    """List portfolios available in SonarQube."""

    TOOL_NAME: str = "list_portfolios"
    ENTERPRISE_ID_PROPERTY: str = "enterpriseId"
    QUERY_PROPERTY: str = "q"
    FAVORITE_PROPERTY: str = "favorite"
    DRAFT_PROPERTY: str = "draft"
    PAGE_INDEX_PROPERTY: str = PAGE_INDEX
    PAGE_SIZE_PROPERTY: str = PAGE_SIZE

    def __init__(
        self,
        server_api_provider: ServerApiProvider,
        is_sonarqube_cloud: bool,
    ) -> None:
        builder = SchemaToolBuilder.for_output(ListPortfoliosToolResponse).set_name(
            self.TOOL_NAME
        ).set_title("List SonarQube Portfolios")

        if is_sonarqube_cloud:
            builder = (
                builder.set_description(
                    "List enterprise portfolios available in SonarQube Cloud with filtering and pagination options."
                )
                .add_string_property(
                    self.ENTERPRISE_ID_PROPERTY,
                    "Enterprise uuid. Can be omitted only if 'favorite' parameter is supplied with value true",
                )
                .add_string_property(self.QUERY_PROPERTY, "Search query to filter portfolios by name")
                .add_boolean_property(
                    self.FAVORITE_PROPERTY,
                    "Required to be true if 'enterpriseId' parameter is omitted. "
                    "If true, only returns portfolios favorited by the logged-in user. "
                    "Cannot be true when 'draft' is true",
                )
                .add_boolean_property(
                    self.DRAFT_PROPERTY,
                    "If true, only returns drafts created by the logged-in user. "
                    "Cannot be true when 'favorite' is true",
                )
                .add_number_property(self.PAGE_INDEX_PROPERTY, "Index of the page to fetch (default: 1)")
                .add_number_property(self.PAGE_SIZE_PROPERTY, "Size of the page to fetch (default: 50)")
            )
        else:
            builder = (
                builder.set_description(
                    "List portfolios available in SonarQube Server with filtering and pagination options."
                )
                .add_string_property(
                    self.QUERY_PROPERTY,
                    "Search query to filter portfolios by name or key",
                )
                .add_boolean_property(
                    self.FAVORITE_PROPERTY,
                    "If true, only returns favorite portfolios",
                )
                .add_number_property(self.PAGE_INDEX_PROPERTY, "1-based page number (default: 1)")
                .add_number_property(self.PAGE_SIZE_PROPERTY, "Page size, max 500 (default: 100)")
            )

        definition = builder.set_read_only_hint().build()
        super().__init__(definition, ToolCategory.PORTFOLIOS)
        self._server_api_provider = server_api_provider
        self._is_sonarqube_cloud = is_sonarqube_cloud

    async def execute(self, arguments: _Arguments) -> _Result:
        try:
            if self._is_sonarqube_cloud:
                return await self._execute_for_cloud(arguments)
            return await self._execute_for_server(arguments)
        except Exception as exc:  # noqa: BLE001
            return _Result.failure(f"An error occurred during the tool execution: {exc}")

    async def _execute_for_cloud(self, arguments: _Arguments) -> _Result:
        enterprise_id = arguments.get_optional_string(self.ENTERPRISE_ID_PROPERTY)
        query = arguments.get_optional_string(self.QUERY_PROPERTY)
        favorite = arguments.get_optional_boolean(self.FAVORITE_PROPERTY)
        draft = arguments.get_optional_boolean(self.DRAFT_PROPERTY)
        page_index = arguments.get_optional_integer(self.PAGE_INDEX_PROPERTY)
        page_size = arguments.get_optional_integer(self.PAGE_SIZE_PROPERTY)

        validation_error = _validate_cloud_parameters(enterprise_id, favorite, draft)
        if validation_error is not None:
            return _Result.failure(validation_error)

        api = await self._server_api_provider.get()
        api_response = await api.enterprises_api().list_portfolios(
            enterprise_id, query, favorite, draft, page_index, page_size
        )
        response = _build_cloud_response(api_response)
        return _Result.success(response)

    async def _execute_for_server(self, arguments: _Arguments) -> _Result:
        query = arguments.get_optional_string(self.QUERY_PROPERTY)
        favorite = arguments.get_optional_boolean(self.FAVORITE_PROPERTY)
        page_index = arguments.get_optional_integer(self.PAGE_INDEX_PROPERTY)
        page_size = arguments.get_optional_integer(self.PAGE_SIZE_PROPERTY)

        api = await self._server_api_provider.get()
        api_response = await api.views_api().search(query, favorite, page_index, page_size)
        response = _build_server_response(api_response)
        return _Result.success(response)


def _validate_cloud_parameters(
    enterprise_id: str | None,
    favorite: bool | None,
    draft: bool | None,
) -> str | None:
    if (not enterprise_id or not enterprise_id.strip()) and not favorite:
        return "Either 'enterpriseId' must be provided or 'favorite' must be true"
    if favorite is True and draft is True:
        return "Parameters 'favorite' and 'draft' cannot both be true at the same time"
    return None


def _build_cloud_response(response: PortfoliosResponse) -> ListPortfoliosToolResponse:
    portfolios: list[CloudPortfolio] = [
        CloudPortfolio(
            id=p.id,
            name=p.name,
            description=p.description,
            enterpriseId=p.enterprise_id,
            selection=p.selection,
            isDraft=p.is_draft,
            draftStage=p.draft_stage,
            tags=p.tags,
        )
        for p in response.portfolios
    ]
    paging: ListPortfoliosPaging | None = None
    if response.page is not None:
        paging = ListPortfoliosPaging(
            pageIndex=response.page.page_index,
            pageSize=response.page.page_size,
            total=response.page.total,
        )
    return ListPortfoliosToolResponse(portfolios=portfolios, paging=paging)


def _build_server_response(response: SearchResponse) -> ListPortfoliosToolResponse:
    portfolios: list[ServerPortfolio] = [
        ServerPortfolio(
            key=c.key,
            name=c.name,
            qualifier=c.qualifier,
            visibility=c.visibility,
            isFavorite=c.is_favorite,
        )
        for c in response.components
    ]
    paging: ListPortfoliosPaging | None = None
    p = response.paging
    if p is not None:
        paging = ListPortfoliosPaging(
            pageIndex=p.page_index,
            pageSize=p.page_size,
            total=p.total,
        )
    return ListPortfoliosToolResponse(portfolios=portfolios, paging=paging)
