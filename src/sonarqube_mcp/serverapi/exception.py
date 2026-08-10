# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
from __future__ import annotations


class SonarMcpException(Exception):
    """Base exception for all SonarQube MCP errors."""

    def __init__(self, msg: str, cause: BaseException | None = None) -> None:
        super().__init__(msg)
        self.__cause__ = cause


class ServerApiException(SonarMcpException):
    """Raised when SonarQube server returns an error response."""

    def __init__(self, message: str) -> None:
        super().__init__(f"SonarQube answered with {message}")


class ForbiddenException(ServerApiException):
    """Raised on HTTP 403 Forbidden responses."""

    def __init__(self, message: str) -> None:
        super().__init__(message)


class NotFoundException(ServerApiException):
    """Raised on HTTP 404 Not Found responses."""

    def __init__(self, msg: str) -> None:
        super().__init__(msg)


class UnauthorizedException(ServerApiException):
    """Raised on HTTP 401 Unauthorized responses."""

    def __init__(self, message: str) -> None:
        super().__init__(message)


class ServerInternalErrorException(ServerApiException):
    """Raised on HTTP 5xx server error responses."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
