# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""SearchDependencyRisksTool.

Ported from:
  tools/dependencyrisks/SearchDependencyRisksTool.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.features.enums import Feature
from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.serverapi.sca.responses import DependencyRisksResponse, IssueRelease
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.branch_pr_context import BranchPullRequestContext
from sonarqube_mcp.tools.dependencyrisks.responses import (
    SearchDependencyRisksAssignee,
    SearchDependencyRisksIssueRelease,
    SearchDependencyRisksPaging,
    SearchDependencyRisksRelease,
    SearchDependencyRisksToolResponse,
)
from sonarqube_mcp.tools.parameters import PAGE_INDEX, PAGE_SIZE, PROJECT_KEY
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder
from sonarqube_mcp.version_check import SonarQubeVersionChecker


class SearchDependencyRisksTool(Tool):
    """Search for software composition analysis issues (dependency risks) of a project."""

    TOOL_NAME: str = "search_dependency_risks"
    PROJECT_KEY_PROPERTY: str = PROJECT_KEY
    BRANCH_PROPERTY: str = BranchPullRequestContext.BRANCH_PROPERTY
    PULL_REQUEST_PROPERTY: str = BranchPullRequestContext.PULL_REQUEST_PROPERTY
    PAGE_INDEX_PROPERTY: str = PAGE_INDEX
    PAGE_SIZE_PROPERTY: str = PAGE_SIZE

    def __init__(
        self,
        server_api_provider: ServerApiProvider,
        sonarqube_version_checker: SonarQubeVersionChecker,
        configured_project_key: str | None,
    ) -> None:
        definition = (
            SchemaToolBuilder.for_output(SearchDependencyRisksToolResponse)
            .set_name(self.TOOL_NAME)
            .set_title("Search SonarQube Dependency Risks")
            .set_description(
                "Search for software composition analysis issues (dependency risks) of a project, "
                "paired with releases that appear in the analyzed project, application, or portfolio."
            )
            .add_project_key_property(self.PROJECT_KEY_PROPERTY, configured_project_key)
            .add_branch_and_pull_request_properties()
            .add_number_property(
                self.PAGE_INDEX_PROPERTY,
                "An optional page index (1-based). Defaults to 1.",
            )
            .add_number_property(
                self.PAGE_SIZE_PROPERTY,
                "An optional page size. Must be greater than 0 and less than or equal to 500. Defaults to 100.",
            )
            .set_read_only_hint()
            .build()
        )
        super().__init__(definition, ToolCategory.DEPENDENCY_RISKS)
        self._server_api_provider = server_api_provider
        self._sonarqube_version_checker = sonarqube_version_checker
        self._configured_project_key = configured_project_key

    async def execute(self, arguments: _Arguments) -> _Result:
        api = await self._server_api_provider.get()

        if not api.is_sonarqube_cloud():
            is_new_enough = (
                await self._sonarqube_version_checker.is_sonarqube_server_version_higher_or_equals_than(
                    "2025.4"
                )
            )
            if not is_new_enough:
                return _Result.failure(
                    "Search Dependency Risks tool is not available because it requires "
                    "SonarQube Server 2025.4 Enterprise or higher."
                )

        if api.is_sonarqube_cloud() and not await api.sca_api().is_sca_enabled():
            return _Result.failure(
                "Search Dependency Risks tool is not available in your SonarQube Cloud organization "
                "because Advanced Security is not enabled."
            )

        if not api.is_sonarqube_cloud():
            features = await api.features_api().list_features()
            if Feature.SCA not in features:
                return _Result.failure(
                    "Search Dependency Risks tool is not available for SonarQube Server because "
                    "Advanced Security is not enabled."
                )

        project_key = arguments.get_project_key_with_fallback(
            self.PROJECT_KEY_PROPERTY, self._configured_project_key
        )
        branch_pr = BranchPullRequestContext.from_arguments(arguments)
        page_index = arguments.get_optional_integer(self.PAGE_INDEX_PROPERTY)
        page_size = arguments.get_optional_integer(self.PAGE_SIZE_PROPERTY)

        validation_error = branch_pr.validation_error()
        if validation_error is not None:
            return validation_error

        response = await api.sca_api().get_dependency_risks(
            project_key, branch_pr.branch, branch_pr.pull_request, page_index, page_size
        )
        tool_response = _build_structured_content(response)
        return _Result.success(tool_response)


def _build_structured_content(response: DependencyRisksResponse) -> SearchDependencyRisksToolResponse:
    issues_releases_data = response.issues_releases or []
    issue_releases = [_map_issue_release(ir) for ir in issues_releases_data]

    page = response.page
    paging = SearchDependencyRisksPaging(
        pageIndex=page.page_index if page and page.page_index is not None else 1,
        pageSize=page.page_size if page and page.page_size is not None else 100,
        total=page.total if page and page.total is not None else 0,
    )

    return SearchDependencyRisksToolResponse(issuesReleases=issue_releases, paging=paging)


def _map_issue_release(ir: IssueRelease) -> SearchDependencyRisksIssueRelease:
    release: SearchDependencyRisksRelease | None = None
    if ir.release is not None:
        r = ir.release
        release = SearchDependencyRisksRelease(
            packageName=r.package_name or "",
            version=r.version or "",
            packageManager=r.package_manager or "",
            newlyIntroduced=r.newly_introduced,
            directSummary=r.direct_summary,
        )

    assignee: SearchDependencyRisksAssignee | None = None
    if ir.assignee is not None:
        assignee = SearchDependencyRisksAssignee(name=ir.assignee.name or "")

    return SearchDependencyRisksIssueRelease(
        key=ir.key or "",
        severity=ir.severity or "",
        type=ir.type or "",
        quality=ir.quality or "",
        status=ir.status or "",
        createdAt=ir.created_at or "",
        vulnerabilityId=ir.vulnerability_id,
        cvssScore=ir.cvss_score,
        release=release,
        assignee=assignee,
    )
