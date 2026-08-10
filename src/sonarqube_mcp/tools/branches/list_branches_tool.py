# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""ListBranchesTool.

Ported from:
  tools/branches/ListBranchesTool.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.branches.responses import Branch, BranchesListResponse
from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.branches.enums import (
    BRANCH_TYPES_FILTER_VALUES,
    matches_branch_types_filter,
    parse_cloud_branch_type,
    parse_quality_gate_status,
)
from sonarqube_mcp.tools.branches.responses import (
    ListBranchesCloudBranch,
    ListBranchesServerBranch,
    ListBranchesToolCloudResponse,
    ListBranchesToolServerResponse,
)
from sonarqube_mcp.tools.parameters import PROJECT_KEY
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder

_CLOUD_DESCRIPTION = (
    "List analyzed branches for a SonarQube Cloud project (long-lived and short-lived). "
    "Use returned branch names as the branch parameter on other tools "
    "(e.g. get_project_quality_gate_status, get_component_measures). "
    "Check the type field: LONG for main/develop, SHORT for feature branches analyzed without pull requests. "
    "For pull request analysis, use list_pull_requests instead."
)

_SERVER_DESCRIPTION = (
    "List analyzed branches for a SonarQube Server project. "
    "Use returned branch names as the branch parameter on other tools "
    "(e.g. get_project_quality_gate_status, get_component_measures). "
    "For pull request analysis, use list_pull_requests instead."
)


class ListBranchesTool(Tool):
    """List analyzed branches for a project."""

    TOOL_NAME: str = "list_branches"
    PROJECT_KEY_PROPERTY: str = PROJECT_KEY
    BRANCH_TYPES_PROPERTY: str = "branchTypes"

    def __init__(
        self,
        server_api_provider: ServerApiProvider,
        is_sonarqube_cloud: bool,
        configured_project_key: str | None,
    ) -> None:
        if is_sonarqube_cloud:
            builder = SchemaToolBuilder.for_output(ListBranchesToolCloudResponse)
        else:
            builder = SchemaToolBuilder.for_output(ListBranchesToolServerResponse)

        builder = (
            builder.set_name(self.TOOL_NAME)
            .set_title("List SonarQube Branches")
            .set_description(_CLOUD_DESCRIPTION if is_sonarqube_cloud else _SERVER_DESCRIPTION)
            .add_project_key_property(self.PROJECT_KEY_PROPERTY, configured_project_key)
        )

        if is_sonarqube_cloud:
            builder = builder.add_enum_property(
                self.BRANCH_TYPES_PROPERTY,
                BRANCH_TYPES_FILTER_VALUES,
                "Filter branches by type. ALL (default) returns all analyzed branches; "
                "LONG returns long-lived branches only; SHORT returns short-lived branches only.",
            )

        definition = builder.set_read_only_hint().build()
        super().__init__(definition, ToolCategory.PROJECTS)
        self._server_api_provider = server_api_provider
        self._is_sonarqube_cloud = is_sonarqube_cloud
        self._configured_project_key = configured_project_key

    async def execute(self, arguments: _Arguments) -> _Result:
        project_key = arguments.get_project_key_with_fallback(
            self.PROJECT_KEY_PROPERTY, self._configured_project_key
        )
        api = await self._server_api_provider.get()
        response = await api.project_branches_api().list_branches(project_key)

        if self._is_sonarqube_cloud:
            return _execute_for_cloud(arguments, project_key, response)
        return _execute_for_server(project_key, response)


def _execute_for_cloud(
    arguments: _Arguments,
    project_key: str,
    response: BranchesListResponse,
) -> _Result:
    branch_types_filter = arguments.get_optional_enum_value(
        ListBranchesTool.BRANCH_TYPES_PROPERTY, BRANCH_TYPES_FILTER_VALUES
    )
    branches_data: list[Branch] = response.branches or []
    cloud_branches = [
        ListBranchesCloudBranch(
            name=b.name,
            isMain=b.is_main,
            type=parse_cloud_branch_type(b.type),
            qualityGateStatus=(
                parse_quality_gate_status(b.status.quality_gate_status) if b.status else None
            ),
            analysisDate=b.analysis_date,
            branchId=b.branch_id,
            mergeBranch=b.merge_branch,
        )
        for b in branches_data
        if matches_branch_types_filter(b.type, branch_types_filter)
    ]
    tool_response = ListBranchesToolCloudResponse(
        projectKey=project_key,
        totalBranches=len(cloud_branches),
        branches=cloud_branches,
    )
    return _Result.success(tool_response)


def _execute_for_server(
    project_key: str,
    response: BranchesListResponse,
) -> _Result:
    branches_data: list[Branch] = response.branches or []
    server_branches = [
        ListBranchesServerBranch(
            name=b.name,
            isMain=b.is_main,
            qualityGateStatus=(
                parse_quality_gate_status(b.status.quality_gate_status) if b.status else None
            ),
            analysisDate=b.analysis_date,
            branchId=b.branch_id,
        )
        for b in branches_data
    ]
    tool_response = ListBranchesToolServerResponse(
        projectKey=project_key,
        totalBranches=len(server_branches),
        branches=server_branches,
    )
    return _Result.success(tool_response)
