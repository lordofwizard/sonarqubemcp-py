# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""CreateWebhookTool.

Ported from:
  tools/webhooks/CreateWebhookTool.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.parameters import PROJECT_KEY
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder
from sonarqube_mcp.tools.webhooks.responses import CreateWebhookToolResponse


class CreateWebhookTool(Tool):
    """Create a new webhook for the instance or project."""

    TOOL_NAME: str = "create_webhook"
    NAME_PROPERTY: str = "name"
    URL_PROPERTY: str = "url"
    PROJECT_PROPERTY: str = PROJECT_KEY
    SECRET_PROPERTY: str = "secret"

    def __init__(
        self,
        server_api_provider: ServerApiProvider,
        is_sonarqube_cloud: bool,
    ) -> None:
        scope = "organization or project" if is_sonarqube_cloud else "instance or project"
        description = (
            f"Create a new webhook for the {scope}. "
            "Requires 'Administer' permission on the specified project, or global 'Administer' permission."
        )
        definition = (
            SchemaToolBuilder.for_output(CreateWebhookToolResponse)
            .set_name(self.TOOL_NAME)
            .set_title("Create SonarQube Webhook")
            .set_description(description)
            .add_required_string_property(
                self.NAME_PROPERTY,
                "Name displayed in the administration console of webhooks (max 100 chars)",
            )
            .add_required_string_property(
                self.URL_PROPERTY,
                "Server endpoint that will receive the webhook payload (max 512 chars)",
            )
            .add_string_property(
                self.PROJECT_PROPERTY,
                "The key of the project that will own the webhook (max 400 chars)",
            )
            .add_string_property(
                self.SECRET_PROPERTY,
                "If provided, secret will be used as the key to generate the HMAC hex digest value "
                "in the 'X-Sonar-Webhook-HMAC-SHA256' header (16-200 chars)",
            )
            .build()
        )
        super().__init__(definition, ToolCategory.WEBHOOKS)
        self._server_api_provider = server_api_provider

    async def execute(self, arguments: _Arguments) -> _Result:
        name = arguments.get_string_or_throw(self.NAME_PROPERTY)
        url = arguments.get_string_or_throw(self.URL_PROPERTY)
        project = arguments.get_optional_string(self.PROJECT_PROPERTY)
        secret = arguments.get_optional_string(self.SECRET_PROPERTY)

        api = await self._server_api_provider.get()
        api_response = await api.webhooks_api().create_webhook(name, url, project, secret)
        webhook = api_response.webhook

        response = CreateWebhookToolResponse(
            key=webhook.key,
            name=webhook.name,
            url=webhook.url,
            hasSecret=webhook.has_secret,
        )
        return _Result.success(response)
