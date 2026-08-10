# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Feature enum for the Features REST API.

Ported from:
  serverapi/features/Feature.java
"""
from __future__ import annotations

from enum import StrEnum


class Feature(StrEnum):
    SCA = "sca"

    @classmethod
    def from_key(cls, key: str) -> Feature | None:
        """Return the ``Feature`` whose key matches, or ``None`` if unknown."""
        for member in cls:
            if member.value == key:
                return member
        return None
