# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""ServerApiProvider — abstract provider for ServerApi instances.

In stdio mode: returns the global ServerApi created at startup.
In HTTP mode: creates per-request ServerApi instances using the client
token from the ``Authorization: Bearer`` header.

``ServerApi`` is imported only under ``TYPE_CHECKING`` to avoid circular
imports at module load time (ServerApi depends on serverapi sub-packages
which are not yet ported in Phase B).
"""
from __future__ import annotations

import abc
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sonarqube_mcp.serverapi.server_api import ServerApi


class ServerApiProvider(abc.ABC):
    """Abstract provider for ``ServerApi`` instances."""

    @abc.abstractmethod
    async def get(self) -> ServerApi: ...
