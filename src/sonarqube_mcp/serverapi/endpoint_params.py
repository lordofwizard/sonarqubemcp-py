# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
from __future__ import annotations

from pydantic import ConfigDict
from pydantic.dataclasses import dataclass


@dataclass(frozen=True, config=ConfigDict(extra="ignore"))
class EndpointParams:
    """SonarQube Server or Cloud endpoint parameters.

    ``is_sonarqube_cloud`` must be set explicitly by the caller; it is the
    single authoritative source of truth.

    Mirrors Java ``record EndpointParams(String baseUrl, @Nullable String organization,
    @Nullable String apiBaseUrl, boolean isSonarQubeCloud)``.
    """

    base_url: str
    organization: str | None
    api_base_url: str | None
    is_sonarqube_cloud: bool
