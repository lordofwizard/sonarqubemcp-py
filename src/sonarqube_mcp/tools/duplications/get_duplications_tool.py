# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""GetDuplicationsTool.

Ported from:
  tools/duplications/GetDuplicationsTool.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.duplications.responses import DuplicationsResponse
from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.branch_pr_context import BranchPullRequestContext
from sonarqube_mcp.tools.duplications.responses import (
    GetDuplicationsToolResponse,
    GetDuplicationsToolResponseBlock,
    GetDuplicationsToolResponseDuplication,
    GetDuplicationsToolResponseFileInfo,
)
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder


class GetDuplicationsTool(Tool):
    """Get duplications for a file."""

    TOOL_NAME: str = "get_duplications"
    KEY_PROPERTY: str = "key"
    BRANCH_PROPERTY: str = BranchPullRequestContext.BRANCH_PROPERTY
    PULL_REQUEST_PROPERTY: str = BranchPullRequestContext.PULL_REQUEST_PROPERTY

    def __init__(self, server_api_provider: ServerApiProvider) -> None:
        definition = (
            SchemaToolBuilder.for_output(GetDuplicationsToolResponse)
            .set_name(self.TOOL_NAME)
            .set_title("Get SonarQube Code Duplications")
            .set_description(
                "Get duplications for a file. Requires Browse permission on file's project"
            )
            .add_required_string_property(
                self.KEY_PROPERTY, "File key (e.g. my_project:src/foo/Bar.php)"
            )
            .add_branch_and_pull_request_properties()
            .set_read_only_hint()
            .build()
        )
        super().__init__(definition, ToolCategory.DUPLICATIONS)
        self._server_api_provider = server_api_provider

    async def execute(self, arguments: _Arguments) -> _Result:
        key = arguments.get_string_or_throw(self.KEY_PROPERTY)
        branch_pull_request = BranchPullRequestContext.from_arguments(arguments)
        validation_error = branch_pull_request.validation_error()
        if validation_error is not None:
            return validation_error

        server_api = await self._server_api_provider.get()
        duplications_response = await server_api.duplications_api().get_duplications(
            key=key,
            branch=branch_pull_request.branch,
            pull_request=branch_pull_request.pull_request,
        )
        response = _build_structured_content(duplications_response)
        return _Result.success(response)


def _build_structured_content(
    duplications_response: DuplicationsResponse,
) -> GetDuplicationsToolResponse:
    duplications = [
        GetDuplicationsToolResponseDuplication(
            blocks=[
                GetDuplicationsToolResponseBlock.model_validate({
                    "from": block.from_,
                    "size": block.size,
                    "fileName": (
                        duplications_response.files[block.ref].name
                        if block.ref in duplications_response.files
                        and duplications_response.files[block.ref].name is not None
                        else ""
                    ),
                    "fileKey": (
                        duplications_response.files[block.ref].key
                        if block.ref in duplications_response.files
                        else ""
                    ),
                })
                for block in duplication.blocks
            ]
        )
        for duplication in duplications_response.duplications
    ]

    files = [
        GetDuplicationsToolResponseFileInfo(key=file_info.key, name=file_info.name or "")
        for file_info in duplications_response.files.values()
    ]

    return GetDuplicationsToolResponse(duplications=duplications, files=files)
