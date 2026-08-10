# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""ProjectBranchesApi — async REST client for /api/project_branches/*.

Ported from:
  serverapi/branches/ProjectBranchesApi.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.branches.responses import BranchesListResponse
from sonarqube_mcp.serverapi.helper import ServerApiHelper
from sonarqube_mcp.serverapi.url_builder import UrlBuilder


class ProjectBranchesApi:
    BRANCHES_LIST_PATH = "/api/project_branches/list"

    def __init__(self, helper: ServerApiHelper) -> None:
        self._helper = helper

    async def list_branches(self, project_key: str) -> BranchesListResponse:
        url = (
            UrlBuilder(self.BRANCHES_LIST_PATH)
            .add_param("project", project_key)
            .build()
        )
        response = await self._helper.get(url)
        return BranchesListResponse.model_validate_json(response.body_as_string())

    async def get_project_id(self, project_key: str) -> str | None:
        """Resolve the project's internal id from its key.

        On SonarQube Cloud the ``branchId`` of a project's main branch is the
        project id, so we read it from the main branch returned by
        ``api/project_branches/list``.  Returns ``None`` when no main branch
        can be found.
        """
        branches = await self.list_branches(project_key)
        if branches is None or branches.branches is None:
            return None
        for branch in branches.branches:
            if branch.is_main:
                return branch.branch_id
        return None
