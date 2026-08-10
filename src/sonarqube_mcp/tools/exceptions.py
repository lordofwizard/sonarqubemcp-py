# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
from __future__ import annotations

from sonarqube_mcp.serverapi.exception import SonarMcpException


class MissingRequiredArgumentException(SonarMcpException):
    """Raised when a required tool argument is absent or blank.

    The ``argument_name`` attribute names the missing parameter, mirroring
    the Java ``MissingRequiredArgumentException`` field.
    """

    def __init__(self, argument_name: str) -> None:
        super().__init__(f"Missing required argument: {argument_name}")
        self.argument_name: str = argument_name
