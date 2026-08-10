# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""ProxiedMcpServerConfig — port of client/ProxiedMcpServerConfig.java.

Java original is a ``record`` with a compact constructor that validates and
copies every field.  We use a pydantic ``BaseModel`` with validators to
match that behaviour exactly.
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from sonarqube_mcp.client.transport_mode import TransportMode


class ProxiedMcpServerConfig(BaseModel):
    """Immutable configuration for a single proxied MCP server.

    Mirrors the Java record of the same name.
    """

    model_config = ConfigDict(frozen=True)

    name: str
    command: str
    args: tuple[str, ...] = ()
    env: dict[str, str] = {}
    inherits: tuple[str, ...] = ()
    supported_transports: frozenset[TransportMode] = frozenset()

    @field_validator("name")
    @classmethod
    def _validate_name(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Proxied MCP server name cannot be null or blank")
        return v

    @field_validator("command")
    @classmethod
    def _validate_command(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Proxied MCP server command cannot be null or blank")
        return v

    @model_validator(mode="after")
    def _validate_transports(self) -> ProxiedMcpServerConfig:
        if not self.supported_transports:
            raise ValueError(
                "Proxied MCP server must support at least one transport mode"
            )
        return self

    def supports_transport(self, transport_mode: TransportMode) -> bool:
        """Return ``True`` when *transport_mode* is in ``supported_transports``."""
        return transport_mode in self.supported_transports
