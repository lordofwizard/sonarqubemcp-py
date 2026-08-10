# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""ListWebhooksTool.

Ported from:
  tools/webhooks/ListWebhooksTool.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.serverapi.webhooks.responses import ListWebhook
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.parameters import PROJECT_KEY
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder
from sonarqube_mcp.tools.webhooks.responses import ListWebhooksToolResponse, ListWebhooksToolWebhook


class ListWebhooksTool(Tool):
    """List all webhooks for the instance or project."""

    TOOL_NAME: str = "list_webhooks"
    PROJECT_PROPERTY: str = PROJECT_KEY

    def __init__(
        self,
        server_api_provider: ServerApiProvider,
        is_sonarqube_cloud: bool,
    ) -> None:
        scope = "organization or project" if is_sonarqube_cloud else "instance or project"
        description = (
            f"List all webhooks for the {scope}. "
            "Requires 'Administer' permission on the specified project, or global 'Administer' permission."
        )
        definition = (
            SchemaToolBuilder.for_output(ListWebhooksToolResponse)
            .set_name(self.TOOL_NAME)
            .set_title("List SonarQube Webhooks")
            .set_description(description)
            .add_string_property(
                self.PROJECT_PROPERTY,
                "Optional project key to list project-specific webhooks",
            )
            .set_read_only_hint()
            .build()
        )
        super().__init__(definition, ToolCategory.WEBHOOKS)
        self._server_api_provider = server_api_provider

    async def execute(self, arguments: _Arguments) -> _Result:
        project = arguments.get_optional_string(self.PROJECT_PROPERTY)
        api = await self._server_api_provider.get()
        response = await api.webhooks_api().list_webhooks(project)
        tool_response = _build_structured_content(response.webhooks)
        return _Result.success(tool_response)


def _build_structured_content(webhooks: list[ListWebhook]) -> ListWebhooksToolResponse:
    webhook_list = [
        ListWebhooksToolWebhook(key=w.key, name=w.name, url=w.url, hasSecret=w.has_secret)
        for w in webhooks
    ]
    return ListWebhooksToolResponse(webhooks=webhook_list)
