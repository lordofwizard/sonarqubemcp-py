# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""UsersApi — async REST client for /api/users/*.

Ported from:
  serverapi/users/UsersApi.java
"""
from __future__ import annotations

from sonarqube_mcp.logging import McpLogger
from sonarqube_mcp.serverapi.helper import ServerApiHelper
from sonarqube_mcp.serverapi.users.responses import CurrentUserResponse

_LOG = McpLogger.get_instance()


class UsersApi:
    CURRENT_USER_PATH = "/api/users/current"

    def __init__(self, helper: ServerApiHelper) -> None:
        self._helper = helper

    async def get_current_user_id(self) -> str | None:
        """Return the UUID of the currently authenticated user.

        Available on SonarQube Cloud and SonarQube Server 2025.6+.
        Returns ``None`` on any error.
        """
        try:
            response = await self._helper.get(self.CURRENT_USER_PATH)
            dto = CurrentUserResponse.model_validate_json(response.body_as_string())
            return dto.id
        except Exception as e:  # noqa: BLE001
            _LOG.debug("Could not retrieve current user id: %s", str(e))
            return None
