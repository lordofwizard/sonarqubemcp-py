# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""AnalyticsEvent — abstract base for all analytics event types.

Ported from analytics/AnalyticsEvent.java (interface).
"""
from __future__ import annotations

from abc import ABC, abstractmethod


class AnalyticsEvent(ABC):
    """Abstract base class for analytics events.

    Sub-classes must provide ``event_type`` and ``event_version``.
    """

    @abstractmethod
    def event_type(self) -> str: ...

    @abstractmethod
    def event_version(self) -> str: ...


__all__ = ["AnalyticsEvent"]
