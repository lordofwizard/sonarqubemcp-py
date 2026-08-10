# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""SonarQubeVersionChecker — validates server version before operations.

Mirrors Java ``SonarQubeVersionChecker``.  The ``ServerApi`` import is
deferred to avoid circular imports; ``ServerApi`` will be wired in Phase C.

The minimal supported version matches the Java constant:
  MINIMAL_SUPPORTED_SONARQUBE_SERVER_VERSION = Version.create("10.9")
which is described in the Java comment as "enables us to check for both SQS
and SQCB" (effectively SQS 2025.1 / SQCB 25.1).
"""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sonarqube_mcp.serverapi.server_api import ServerApi

_MINIMAL_VERSION = "10.9"
_UNSUPPORTED_MSG = (
    "SonarQube server version is not supported, minimal version is SQS 2025.1 or SQCB 25.1"
)


def _parse_version(version_string: str) -> tuple[int, ...]:
    """Parse a dotted version string into a tuple of ints for comparison."""
    parts: list[int] = []
    for segment in version_string.split("."):
        try:
            parts.append(int(segment))
        except ValueError:
            break  # stop at non-numeric suffix
    return tuple(parts)


def _satisfies_min_requirement(version: str, min_version: str) -> bool:
    return _parse_version(version) >= _parse_version(min_version)


class SonarQubeVersionChecker:
    """Checks that a connected SonarQube Server instance meets the minimum version requirement."""

    def __init__(self, server_api: ServerApi) -> None:
        self._server_api = server_api

    async def fail_if_sonarqube_server_version_is_not_supported(self) -> None:
        """Raise ``RuntimeError`` when the server version is below the minimum.

        Does nothing when connected to SonarQube Cloud (version check is
        not applicable there).
        """
        if not self._server_api.is_sonarqube_cloud():
            status = await self._server_api.system_api().get_status()
            version = status.version
            if not _satisfies_min_requirement(version, _MINIMAL_VERSION):
                raise RuntimeError(_UNSUPPORTED_MSG)

    async def is_sonarqube_server_version_higher_or_equals_than(self, min_version: str) -> bool:
        """Return True when the server version is at or above *min_version*.

        Always returns False for SonarQube Cloud.
        """
        if not self._server_api.is_sonarqube_cloud():
            status = await self._server_api.system_api().get_status()
            return _satisfies_min_requirement(status.version, min_version)
        return False
