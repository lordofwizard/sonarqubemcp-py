# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Branch-related enums and helper functions.

Ported from:
  tools/branches/BranchTypes.java
"""
from __future__ import annotations

from enum import StrEnum

BRANCH_TYPES_FILTER_VALUES: list[str] = ["ALL", "LONG", "SHORT"]


class CloudBranchType(StrEnum):
    """Branch type on SonarQube Cloud."""

    LONG = "LONG"
    SHORT = "SHORT"


class QualityGateStatus(StrEnum):
    """Quality gate status for a branch."""

    OK = "OK"
    ERROR = "ERROR"
    WARN = "WARN"
    NONE = "NONE"


def is_long_lived_branch_type(branch_type: str | None) -> bool:
    """Return True for LONG or BRANCH type values."""
    return branch_type in ("LONG", "BRANCH")


def matches_branch_types_filter(branch_type: str | None, filter_value: str | None) -> bool:
    """Return True when *branch_type* passes the *filter_value*."""
    if filter_value is None or filter_value == "ALL":
        return True
    if filter_value == "LONG":
        return is_long_lived_branch_type(branch_type)
    if filter_value == "SHORT":
        return branch_type == "SHORT"
    return False


def parse_cloud_branch_type(branch_type: str | None) -> CloudBranchType | None:
    """Parse a string to ``CloudBranchType``, returning None on failure."""
    if branch_type is None:
        return None
    try:
        return CloudBranchType(branch_type)
    except ValueError:
        return None


def parse_quality_gate_status(status: str | None) -> QualityGateStatus | None:
    """Parse a string to ``QualityGateStatus``, returning None on failure."""
    if not status or not status.strip():
        return None
    try:
        return QualityGateStatus(status)
    except ValueError:
        return None


class BranchTypes:
    """Utility class mirroring Java BranchTypes (static methods only)."""

    BRANCH_TYPES_FILTER_VALUES: list[str] = BRANCH_TYPES_FILTER_VALUES

    def __init__(self) -> None:
        raise TypeError("BranchTypes is a utility class and cannot be instantiated")

    @staticmethod
    def is_long_lived_branch_type(branch_type: str | None) -> bool:
        return is_long_lived_branch_type(branch_type)

    @staticmethod
    def matches_branch_types_filter(
        branch_type: str | None, filter_value: str | None
    ) -> bool:
        return matches_branch_types_filter(branch_type, filter_value)

    @staticmethod
    def parse_cloud_branch_type(branch_type: str | None) -> CloudBranchType | None:
        return parse_cloud_branch_type(branch_type)

    @staticmethod
    def parse_quality_gate_status(status: str | None) -> QualityGateStatus | None:
        return parse_quality_gate_status(status)
