# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""SystemApi — async client for the SonarQube System REST API.

Ported from:
  serverapi/system/SystemApi.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.helper import ServerApiHelper
from sonarqube_mcp.serverapi.system.responses import HealthResponse, InfoResponse, StatusResponse
from sonarqube_mcp.serverapi.url_builder import UrlBuilder


class SystemApi:
    """Async client for ``/api/system/*`` endpoints.

    Ported from ``SystemApi.java``.
    """

    HEALTH_PATH = "/api/system/health"
    INFO_PATH = "/api/system/info"
    LOGS_PATH = "/api/system/logs"
    PING_PATH = "/api/system/ping"
    STATUS_PATH = "/api/system/status"

    def __init__(self, helper: ServerApiHelper) -> None:
        self._helper = helper

    async def get_health(self) -> HealthResponse:
        async with await self._helper.get(self.HEALTH_PATH) as response:
            return HealthResponse.model_validate_json(response.body_as_string())

    async def get_info(self) -> InfoResponse:
        async with await self._helper.get(self.INFO_PATH) as response:
            return InfoResponse.model_validate_json(response.body_as_string())

    async def get_logs(self, name: str | None = None) -> str:
        path = self._build_logs_path(name)
        async with await self._helper.get(path) as response:
            return response.body_as_string()

    async def get_ping(self) -> str:
        async with await self._helper.get_anonymous(self.PING_PATH) as response:
            return response.body_as_string()

    async def get_status(self) -> StatusResponse:
        async with await self._helper.get_anonymous(self.STATUS_PATH) as response:
            return StatusResponse.model_validate_json(response.body_as_string())

    @staticmethod
    def _build_logs_path(name: str | None) -> str:
        builder = UrlBuilder(SystemApi.LOGS_PATH)
        if name is not None:
            builder.add_param("name", name)
        return builder.build()
