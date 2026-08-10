# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""SearchDuplicatedFilesTool.

Ported from:
  tools/duplications/SearchDuplicatedFilesTool.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.measures.api import ComponentTreeParams
from sonarqube_mcp.serverapi.measures.responses import (
    ComponentMeasuresResponse,
    ComponentTreeResponse,
    TreeComponent,
)
from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.branch_pr_context import BranchPullRequestContext, Params
from sonarqube_mcp.tools.duplications.responses import (
    SearchDuplicatedFilesToolResponse,
    SearchDuplicatedFilesToolResponseDuplicatedFile,
    SearchDuplicatedFilesToolResponsePaging,
    SearchDuplicatedFilesToolResponseSummary,
)
from sonarqube_mcp.tools.parameters import PAGE_INDEX, PAGE_SIZE, PROJECT_KEY
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder

_DUPLICATED_LINES_METRIC = "duplicated_lines"
_DUPLICATED_BLOCKS_METRIC = "duplicated_blocks"
_DUPLICATED_LINES_DENSITY_METRIC = "duplicated_lines_density"
_DUPLICATION_METRIC_KEYS = [
    _DUPLICATED_LINES_METRIC,
    _DUPLICATED_BLOCKS_METRIC,
    _DUPLICATED_LINES_DENSITY_METRIC,
]
_FILE_QUALIFIER = "FIL"
_STRATEGY = "leaves"
_DEFAULT_PAGE_SIZE = 500
_DEFAULT_PAGE_INDEX = 1
_MAX_PAGE_SIZE = 500
_MAX_PAGES_TO_FETCH = 20


class SearchDuplicatedFilesTool(Tool):
    """Search for files with code duplications in a project."""

    TOOL_NAME: str = "search_duplicated_files"
    PROJECT_KEY_PROPERTY: str = PROJECT_KEY
    BRANCH_PROPERTY: str = BranchPullRequestContext.BRANCH_PROPERTY
    PULL_REQUEST_PROPERTY: str = BranchPullRequestContext.PULL_REQUEST_PROPERTY
    PAGE_SIZE_PROPERTY: str = PAGE_SIZE
    PAGE_INDEX_PROPERTY: str = PAGE_INDEX

    def __init__(
        self,
        server_api_provider: ServerApiProvider,
        configured_project_key: str | None = None,
    ) -> None:
        definition = (
            SchemaToolBuilder.for_output(SearchDuplicatedFilesToolResponse)
            .set_name(self.TOOL_NAME)
            .set_title("Search SonarQube Files With Duplications")
            .set_description(
                "Search for files with code duplications in a project. "
                "By default, automatically fetches all duplicated files across all pages "
                "(up to 10,000 files max)."
            )
            .add_project_key_property(self.PROJECT_KEY_PROPERTY, configured_project_key)
            .add_branch_and_pull_request_properties()
            .add_number_property(
                self.PAGE_SIZE_PROPERTY,
                "Optional: Number of results per page for manual pagination (max: 500). "
                "If not specified, auto-fetches all duplicated files.",
            )
            .add_number_property(
                self.PAGE_INDEX_PROPERTY,
                "Optional: Page number for manual pagination (starts at 1). "
                "If not specified, auto-fetches all duplicated files.",
            )
            .set_read_only_hint()
            .build()
        )
        super().__init__(definition, ToolCategory.DUPLICATIONS)
        self._server_api_provider = server_api_provider
        self._configured_project_key = configured_project_key

    async def execute(self, arguments: _Arguments) -> _Result:
        project_key = arguments.get_project_key_with_fallback(
            self.PROJECT_KEY_PROPERTY, self._configured_project_key
        )
        branch_pull_request = BranchPullRequestContext.from_arguments(arguments)
        requested_page_size = arguments.get_optional_integer(self.PAGE_SIZE_PROPERTY)
        requested_page_index = arguments.get_optional_integer(self.PAGE_INDEX_PROPERTY)

        validation_error = branch_pull_request.validation_error()
        if validation_error is not None:
            return validation_error

        manual_pagination = requested_page_size is not None or requested_page_index is not None

        if manual_pagination:
            return await self._execute_single_page(
                project_key,
                branch_pull_request,
                requested_page_size if requested_page_size is not None else _DEFAULT_PAGE_SIZE,
                requested_page_index if requested_page_index is not None else _DEFAULT_PAGE_INDEX,
            )

        return await self._execute_auto_fetch(project_key, branch_pull_request)

    async def _execute_single_page(
        self,
        project_key: str,
        branch_pull_request: Params,
        page_size: int,
        page_index: int,
    ) -> _Result:
        if page_size <= 0 or page_size > _MAX_PAGE_SIZE:
            return _Result.failure(f"Page size must be between 1 and {_MAX_PAGE_SIZE}")
        if page_index <= 0:
            return _Result.failure("Page index must be greater than 0")

        server_api = await self._server_api_provider.get()
        project_metrics = await server_api.measures_api().get_component_measures(
            component=project_key,
            branch=branch_pull_request.branch,
            metric_keys=_DUPLICATION_METRIC_KEYS,
            pull_request=branch_pull_request.pull_request,
        )

        params = ComponentTreeParams(
            component=project_key,
            branch=branch_pull_request.branch,
            metric_keys=_DUPLICATION_METRIC_KEYS,
            pull_request=branch_pull_request.pull_request,
            qualifiers=_FILE_QUALIFIER,
            strategy=_STRATEGY,
            sort=None,
            metric_sort=None,
            asc=None,
            page_index=page_index,
            page_size=page_size,
            additional_fields="metrics",
        )
        component_tree = await server_api.measures_api().get_component_tree(params)

        response = _build_structured_content(component_tree, project_metrics)
        return _Result.success(response)

    async def _execute_auto_fetch(
        self,
        project_key: str,
        branch_pull_request: Params,
    ) -> _Result:
        server_api = await self._server_api_provider.get()
        project_metrics = await server_api.measures_api().get_component_measures(
            component=project_key,
            branch=branch_pull_request.branch,
            metric_keys=_DUPLICATION_METRIC_KEYS,
            pull_request=branch_pull_request.pull_request,
        )

        all_duplicated_files: list[TreeComponent] = []
        current_page = 1
        should_continue = True

        while current_page <= _MAX_PAGES_TO_FETCH and should_continue:
            params = ComponentTreeParams(
                component=project_key,
                branch=branch_pull_request.branch,
                metric_keys=_DUPLICATION_METRIC_KEYS,
                pull_request=branch_pull_request.pull_request,
                qualifiers=_FILE_QUALIFIER,
                strategy=_STRATEGY,
                sort=None,
                metric_sort=None,
                asc=None,
                page_index=current_page,
                page_size=_MAX_PAGE_SIZE,
                additional_fields="metrics",
            )
            component_tree = await server_api.measures_api().get_component_tree(params)

            if not component_tree.components:
                should_continue = False
            else:
                duplicated_in_page = [
                    c for c in component_tree.components if _has_duplications(c)
                ]
                all_duplicated_files.extend(duplicated_in_page)

                total_files = component_tree.paging.total
                files_processed = current_page * _MAX_PAGE_SIZE
                if files_processed >= total_files:
                    should_continue = False

                current_page += 1

        response = _build_structured_content_from_files(all_duplicated_files, project_metrics)
        return _Result.success(response)


def _build_structured_content(
    component_tree: ComponentTreeResponse,
    project_metrics: ComponentMeasuresResponse,
) -> SearchDuplicatedFilesToolResponse:
    duplicated_files = [
        _to_duplicated_file(comp)
        for comp in component_tree.components
        if _has_duplications(comp)
    ]

    paging = SearchDuplicatedFilesToolResponsePaging(
        pageIndex=component_tree.paging.page_index,
        pageSize=component_tree.paging.page_size,
        total=component_tree.paging.total,
    )
    summary = _build_summary(project_metrics)
    return SearchDuplicatedFilesToolResponse(
        files=duplicated_files, paging=paging, summary=summary
    )


def _build_structured_content_from_files(
    duplicated_components: list[TreeComponent],
    project_metrics: ComponentMeasuresResponse,
) -> SearchDuplicatedFilesToolResponse:
    duplicated_files = [_to_duplicated_file(comp) for comp in duplicated_components]
    paging = SearchDuplicatedFilesToolResponsePaging(
        pageIndex=1,
        pageSize=len(duplicated_files),
        total=len(duplicated_files),
    )
    summary = _build_summary(project_metrics)
    return SearchDuplicatedFilesToolResponse(
        files=duplicated_files, paging=paging, summary=summary
    )


def _to_duplicated_file(
    component: TreeComponent,
) -> SearchDuplicatedFilesToolResponseDuplicatedFile:
    duplicated_lines = _get_measure_value(component, _DUPLICATED_LINES_METRIC)
    duplicated_blocks = _get_measure_value(component, _DUPLICATED_BLOCKS_METRIC)
    duplicated_lines_density = _get_measure_string_value(
        component, _DUPLICATED_LINES_DENSITY_METRIC
    )
    return SearchDuplicatedFilesToolResponseDuplicatedFile(
        key=component.key,
        name=component.name,
        path=component.path,
        duplicatedLines=duplicated_lines,
        duplicatedBlocks=duplicated_blocks,
        duplicatedLinesDensity=duplicated_lines_density,
    )


def _build_summary(
    project_metrics: ComponentMeasuresResponse,
) -> SearchDuplicatedFilesToolResponseSummary | None:
    if (
        project_metrics.component is None
        or project_metrics.component.measures is None
    ):
        return None

    total_duplicated_lines = _get_project_measure_value(project_metrics, _DUPLICATED_LINES_METRIC)
    total_duplicated_blocks = _get_project_measure_value(
        project_metrics, _DUPLICATED_BLOCKS_METRIC
    )
    overall_density = _get_project_measure_string_value(
        project_metrics, _DUPLICATED_LINES_DENSITY_METRIC
    )

    if (
        total_duplicated_lines is not None
        or total_duplicated_blocks is not None
        or overall_density is not None
    ):
        return SearchDuplicatedFilesToolResponseSummary(
            totalDuplicatedLines=total_duplicated_lines,
            totalDuplicatedBlocks=total_duplicated_blocks,
            overallDuplicationDensity=overall_density,
        )

    return None


def _has_duplications(component: TreeComponent) -> bool:
    if component.measures is None:
        return False
    return any(
        m.metric == _DUPLICATED_LINES_METRIC
        and m.value is not None
        and m.value not in ("0", "0.0")
        for m in component.measures
    )


def _get_measure_value(component: TreeComponent, metric_key: str) -> int | None:
    if component.measures is None:
        return None
    for m in component.measures:
        if m.metric == metric_key:
            return _parse_integer_value(m.value)
    return None


def _parse_integer_value(value: str | None) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except ValueError:
        return None


def _get_measure_string_value(component: TreeComponent, metric_key: str) -> str | None:
    if component.measures is None:
        return None
    for m in component.measures:
        if m.metric == metric_key:
            return m.value
    return None


def _get_project_measure_value(
    project_metrics: ComponentMeasuresResponse, metric_key: str
) -> int | None:
    if project_metrics.component is None or project_metrics.component.measures is None:
        return None
    for m in project_metrics.component.measures:
        if m.metric == metric_key:
            return _parse_integer_value(m.value)
    return None


def _get_project_measure_string_value(
    project_metrics: ComponentMeasuresResponse, metric_key: str
) -> str | None:
    if project_metrics.component is None or project_metrics.component.measures is None:
        return None
    for m in project_metrics.component.measures:
        if m.metric == metric_key:
            return m.value
    return None
