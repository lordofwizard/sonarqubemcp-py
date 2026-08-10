# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""ListEnterprisesTool.

Ported from:
  tools/enterprises/ListEnterprisesTool.java
  tools/enterprises/ListEnterprisesToolResponse.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from sonarqube_mcp.serverapi.enterprises.responses import ListResponse
from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder

# ---------------------------------------------------------------------------
# Response DTO
# ---------------------------------------------------------------------------


class EnterpriseItem(BaseModel):
    """Single enterprise entry in the list response."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    id: str = Field(description="Enterprise unique identifier")
    key: str = Field(description="Enterprise key")
    name: str = Field(description="Enterprise display name")
    avatar: str | None = Field(None, description="Avatar URL")
    default_portfolio_permission_template_id: str | None = Field(
        None,
        alias="defaultPortfolioPermissionTemplateId",
        description="Default portfolio permission template ID",
    )


class ListEnterprisesToolResponse(BaseModel):
    """Structured response for ListEnterprisesTool."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)

    enterprises: list[EnterpriseItem] = Field(
        default_factory=list,
        description="List of available enterprises",
    )


# ---------------------------------------------------------------------------
# Tool
# ---------------------------------------------------------------------------


class ListEnterprisesTool(Tool):
    """List the enterprises available in SonarQube Cloud."""

    TOOL_NAME: str = "list_enterprises"
    ENTERPRISE_KEY_PROPERTY: str = "enterpriseKey"

    def __init__(self, server_api_provider: ServerApiProvider) -> None:
        definition = (
            SchemaToolBuilder.for_output(ListEnterprisesToolResponse)
            .set_name(self.TOOL_NAME)
            .set_title("List SonarQube Cloud Enterprises")
            .set_description(
                "List the enterprises available in SonarQube Cloud that you have access to. "
                "Use this tool to discover enterprise IDs that can be used with other tools."
            )
            .add_string_property(
                self.ENTERPRISE_KEY_PROPERTY,
                "Optional enterprise key to filter results",
            )
            .set_read_only_hint()
            .build()
        )
        super().__init__(definition, ToolCategory.PORTFOLIOS)
        self._server_api_provider = server_api_provider

    async def execute(self, arguments: _Arguments) -> _Result:
        try:
            enterprise_key = arguments.get_optional_string(self.ENTERPRISE_KEY_PROPERTY)
            api = await self._server_api_provider.get()
            response = await api.enterprises_api().list_enterprises(enterprise_key)
            tool_response = _build_structured_content(response)
            return _Result.success(tool_response)
        except Exception as exc:  # noqa: BLE001
            return _Result.failure(
                f"An error occurred during the tool execution: {exc}"
            )


def _build_structured_content(response: ListResponse) -> ListEnterprisesToolResponse:
    enterprises = [
        EnterpriseItem(
            id=e.id,
            key=e.key,
            name=e.name,
            avatar=e.avatar,
            defaultPortfolioPermissionTemplateId=e.default_portfolio_permission_template_id,
        )
        for e in response.enterprises
    ]
    return ListEnterprisesToolResponse(enterprises=enterprises)
