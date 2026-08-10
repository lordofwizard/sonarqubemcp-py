# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""PluginsApi — async client for the SonarQube Plugins REST API.

Ported from:
  serverapi/plugins/PluginsApi.java
"""
from __future__ import annotations

from sonarqube_mcp.http.client import Response
from sonarqube_mcp.serverapi.helper import ServerApiHelper
from sonarqube_mcp.serverapi.plugins.responses import InstalledPluginsResponse


class PluginsApi:
    """Async client for ``/api/plugins/*`` endpoints.

    Ported from ``PluginsApi.java``.
    """

    INSTALLED_PLUGINS_PATH = "/api/plugins/installed"
    DOWNLOAD_PLUGINS_PATH = "/api/plugins/download"

    def __init__(self, helper: ServerApiHelper, is_sonarqube_cloud: bool) -> None:
        self._helper = helper
        self._is_sonarqube_cloud = is_sonarqube_cloud

    async def get_installed(self) -> InstalledPluginsResponse:
        """Fetch the list of installed plugins.

        On SonarQube Cloud, plugin endpoints do not require authentication.
        """
        if self._is_sonarqube_cloud:
            response = await self._helper.get_anonymous(self.INSTALLED_PLUGINS_PATH)
        else:
            response = await self._helper.get(self.INSTALLED_PLUGINS_PATH)
        async with response:
            return InstalledPluginsResponse.model_validate_json(response.body_as_string())

    async def download_plugin(self, plugin_key: str) -> Response:
        """Return the raw HTTP response for the plugin JAR download.

        The caller is responsible for reading and closing the response stream.
        On SonarQube Cloud, plugin endpoints do not require authentication.
        """
        download_path = self.DOWNLOAD_PLUGINS_PATH + "?plugin=" + plugin_key
        if self._is_sonarqube_cloud:
            return await self._helper.raw_get_anonymous(download_path)
        return await self._helper.raw_get(download_path)
