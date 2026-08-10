# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Version — SonarQube version representation with comparison support.

Ported from:
  serverapi/system/Version.java
"""
from __future__ import annotations


class Version:
    """Represents a SonarQube version string with numeric comparison support.

    The version string may optionally include a qualifier (e.g. ``10.3.0-RC1``).
    Only the numeric part before the first ``-`` is used for comparisons.
    """

    def __init__(self, version: str) -> None:
        self._name = version.strip()
        qualifier_position = self._name.find("-")
        name_without_qualifier = self._name[:qualifier_position] if qualifier_position != -1 else self._name
        parts = name_without_qualifier.split(".")
        self._numbers: list[int] = [int(p) for p in parts]

    def satisfies_min_requirement(self, min_requirement: Version) -> bool:
        """Return ``True`` if this version is >= *min_requirement*.

        Matches Java ``Version.satisfiesMinRequirement``: pads the shorter
        number array with zeros before comparing element-by-element.
        """
        max_len = max(len(self._numbers), len(min_requirement._numbers))
        my_nums = self._numbers + [0] * (max_len - len(self._numbers))
        other_nums = min_requirement._numbers + [0] * (max_len - len(min_requirement._numbers))
        for my_val, other_val in zip(my_nums, other_nums, strict=True):
            if my_val != other_val:
                return my_val >= other_val
        return True

    def __str__(self) -> str:
        return self._name

    def __repr__(self) -> str:
        return f"Version({self._name!r})"

    @classmethod
    def create(cls, version: str) -> Version:
        """Factory method matching Java's ``Version.create(String)``."""
        return cls(version)
