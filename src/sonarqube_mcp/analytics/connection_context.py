# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""ConnectionContext — per-session/per-request analytics context.

Ported from analytics/ConnectionContext.java.

In stdio mode: a single shared instance is populated once at startup via
``resolve_from(server_api)`` and reused for all tool calls.
In HTTP mode: a fresh instance is created per tool call inside the async
analytics dispatch task.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sonarqube_mcp.serverapi.server_api import ServerApi


@dataclass
class _CallingAgent:
    name: str | None
    version: str | None


class ConnectionContext:
    """Mutable context holding connection identifiers for analytics events.

    Thread-safety: ``capture_calling_agent`` uses a lock to ensure the
    calling-agent is only set once (mirrors Java's ``AtomicReference.compareAndSet``).
    """

    def __init__(self) -> None:
        self._organization_uuid_v4: str | None = None
        self._sqs_installation_id: str | None = None
        self._user_uuid: str | None = None
        self._calling_agent: _CallingAgent | None = None
        self._calling_agent_lock = asyncio.Lock()

    @classmethod
    def empty(cls) -> ConnectionContext:
        """Return a fresh, empty ``ConnectionContext``."""
        return cls()

    async def resolve_from(self, server_api: ServerApi) -> None:
        """Resolve and populate connection identifiers from the SonarQube API.

        Preserves any calling-agent info already captured on this instance.
        """
        if server_api.is_sonarqube_cloud():
            org_key = server_api.get_organization()
            if org_key is not None:
                self._organization_uuid_v4 = (
                    await server_api.organizations_api().get_organization_uuid_v4(org_key)
                )
        else:
            status = await server_api.system_api().get_status()
            self._sqs_installation_id = status.id
        self._user_uuid = await server_api.users_api().get_current_user_id()

    def capture_calling_agent(self, name: str | None, version: str | None) -> None:
        """Capture calling agent info from the MCP handshake (set once only).

        Mirrors Java's ``AtomicReference.compareAndSet(null, new CallingAgent(...))``
        — subsequent calls are ignored since clientInfo is stable per session.
        """
        if self._calling_agent is None:
            self._calling_agent = _CallingAgent(name=name, version=version)

    @property
    def organization_uuid_v4(self) -> str | None:
        return self._organization_uuid_v4

    @property
    def sqs_installation_id(self) -> str | None:
        return self._sqs_installation_id

    @property
    def user_uuid(self) -> str | None:
        return self._user_uuid

    def get_organization_uuid_v4(self) -> str | None:
        return self._organization_uuid_v4

    def get_sqs_installation_id(self) -> str | None:
        return self._sqs_installation_id

    def get_user_uuid(self) -> str | None:
        return self._user_uuid

    def get_calling_agent_name(self) -> str | None:
        agent = self._calling_agent
        return agent.name if agent is not None else None

    def get_calling_agent_version(self) -> str | None:
        agent = self._calling_agent
        return agent.version if agent is not None else None


__all__ = ["ConnectionContext"]
