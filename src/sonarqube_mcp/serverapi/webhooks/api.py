# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""WebhooksApi — async client for the SonarQube Webhooks REST API.

Ported from:
  serverapi/webhooks/WebhooksApi.java
"""
from __future__ import annotations

from urllib.parse import quote

from sonarqube_mcp.serverapi.helper import ServerApiHelper
from sonarqube_mcp.serverapi.url_builder import UrlBuilder
from sonarqube_mcp.serverapi.webhooks.responses import CreateResponse, ListResponse

FORM_URL_ENCODED_CONTENT_TYPE = "application/x-www-form-urlencoded"


class WebhooksApi:
    """Async client for ``/api/webhooks/*`` endpoints.

    Ported from ``WebhooksApi.java``.
    """

    CREATE_PATH = "/api/webhooks/create"
    LIST_PATH = "/api/webhooks/list"

    def __init__(self, helper: ServerApiHelper) -> None:
        self._helper = helper

    async def create_webhook(
        self,
        name: str,
        url: str,
        project: str | None = None,
        secret: str | None = None,
    ) -> CreateResponse:
        path = self._build_path()
        body = _build_request_body(name, url, project, secret)
        async with await self._helper.post(path, FORM_URL_ENCODED_CONTENT_TYPE, body) as response:
            return CreateResponse.model_validate_json(response.body_as_string())

    async def list_webhooks(self, project: str | None = None) -> ListResponse:
        path = self._build_list_path(project)
        async with await self._helper.get(path) as response:
            return ListResponse.model_validate_json(response.body_as_string())

    def _build_path(self) -> str:
        return (
            UrlBuilder(self.CREATE_PATH)
            .add_param("organization", self._helper.organization)
            .build()
        )

    def _build_list_path(self, project: str | None) -> str:
        return (
            UrlBuilder(self.LIST_PATH)
            .add_param("organization", self._helper.organization)
            .add_param("project", project)
            .build()
        )


def _url_encode(value: str) -> str:
    return quote(value, safe="")


def _build_request_body(
    name: str,
    url: str,
    project: str | None,
    secret: str | None,
) -> str:
    params = [
        "name=" + _url_encode(name),
        "url=" + _url_encode(url),
    ]
    if project is not None:
        params.append("project=" + _url_encode(project))
    if secret is not None:
        params.append("secret=" + _url_encode(secret))
    return "&".join(params)
