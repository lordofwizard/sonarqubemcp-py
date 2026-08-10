# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""ProxiedServerConfigParser — port of client/ProxiedServerConfigParser.java.

Parses the ``proxied-mcp-servers.json`` configuration file and returns a
``ParseResult`` containing validated ``ProxiedMcpServerConfig`` instances.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import structlog

from sonarqube_mcp.client.proxied_config import ProxiedMcpServerConfig
from sonarqube_mcp.client.transport_mode import TransportMode

_LOG = structlog.get_logger(__name__)

_DEFAULT_CONFIG_RESOURCE = "proxied-mcp-servers.json"
_SYSTEM_PROPERTY_OVERRIDE = "proxied.mcp.servers.config.path"


@dataclass
class ParseResult:
    """Mirrors the Java ``ParseResult`` record."""

    success: bool
    configs: list[ProxiedMcpServerConfig] = field(default_factory=list)
    error: str | None = None

    @classmethod
    def success_result(cls, configs: list[ProxiedMcpServerConfig]) -> ParseResult:
        return cls(success=True, configs=configs, error=None)

    @classmethod
    def failure(cls, error: str) -> ParseResult:
        return cls(success=False, configs=[], error=error)


class ProxiedServerConfigParser:
    """Utility class — all methods are static (no instantiation)."""

    def __init__(self) -> None:
        raise TypeError("Utility class — do not instantiate")

    @staticmethod
    def parse() -> ParseResult:
        """Parse the proxied MCP server configuration.

        Resolution order (mirrors Java):
        1. System-property-like env var ``proxied.mcp.servers.config.path``
           (Java used ``System.getProperty``; Python uses ``os.environ``).
        2. Bundled ``resources/proxied-mcp-servers.json`` shipped with the
           package.
        """
        test_config_path = os.environ.get(_SYSTEM_PROPERTY_OVERRIDE)
        if test_config_path is not None:
            try:
                json_text = Path(test_config_path).read_text(encoding="utf-8")
                source = f"file: {test_config_path}"
            except OSError as exc:
                _LOG.error(
                    "Failed to load proxied MCP servers configuration from file",
                    error=str(exc),
                )
                return ParseResult.failure(
                    f"Failed to load configuration from file: {exc}"
                )
        else:
            # Locate the bundled resource alongside the package.
            resource_path = (
                Path(__file__).parent.parent.parent.parent.parent
                / "resources"
                / _DEFAULT_CONFIG_RESOURCE
            )
            if not resource_path.exists():
                # Fallback: look relative to installed package top-level.
                alt = Path(__file__).parent.parent.parent / "resources" / _DEFAULT_CONFIG_RESOURCE
                if alt.exists():
                    resource_path = alt
                else:
                    _LOG.info(
                        "No proxied MCP servers configuration found",
                        path=str(resource_path),
                    )
                    return ParseResult.success_result([])
            try:
                json_text = resource_path.read_text(encoding="utf-8")
                source = f"bundled resource: {resource_path}"
            except OSError as exc:
                _LOG.error(
                    "Failed to load proxied MCP servers configuration",
                    error=str(exc),
                )
                return ParseResult.failure(
                    f"Failed to load bundled configuration: {exc}"
                )

        _LOG.info("Loading proxied MCP servers configuration", source=source)
        return ProxiedServerConfigParser.parse_and_validate_proxied_config(json_text)

    @staticmethod
    def parse_and_validate_proxied_config(json_text: str) -> ParseResult:
        """Parse and validate the JSON configuration string."""
        try:
            raw_list: list[dict[str, Any]] = json.loads(json_text)
            configs: list[ProxiedMcpServerConfig] = []
            for raw in raw_list:
                configs.append(
                    ProxiedServerConfigParser._to_proxied_mcp_server_config(raw)
                )
            _LOG.info(
                "Successfully loaded proxied MCP server(s)",
                count=len(configs),
            )
            return ParseResult.success_result(configs)
        except Exception as exc:  # noqa: BLE001
            error = f"Failed to parse configuration: {exc}"
            _LOG.error(error)
            return ParseResult.failure(error)

    @staticmethod
    def _to_proxied_mcp_server_config(raw: dict[str, Any]) -> ProxiedMcpServerConfig:
        raw_transports: list[str] = raw.get("supportedTransports", [])
        supported_transports: frozenset[TransportMode] = frozenset(
            TransportMode.from_string(t) for t in raw_transports
        )
        return ProxiedMcpServerConfig(
            name=raw["name"],
            command=raw["command"],
            args=tuple(raw.get("args") or []),
            env=dict(raw.get("env") or {}),
            inherits=tuple(raw.get("inherits") or []),
            supported_transports=supported_transports,
        )
