# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""ServerApiHelper — async HTTP helper for SonarQube REST API calls.

All public methods are ``async def``.  Callers must ``await`` them.

Design note: the Java class used ``CompletableFuture.join()`` (blocking) on
every request.  The Python port drops all synchronous wrappers and makes
every method coroutine-native, matching the all-async design decision in the
plan (§4-Phase-B).
"""
from __future__ import annotations

import http
import json
from typing import Protocol
from urllib.parse import urlparse

from sonarqube_mcp.http.client import Response
from sonarqube_mcp.logging import McpLogger
from sonarqube_mcp.serverapi.endpoint_params import EndpointParams
from sonarqube_mcp.serverapi.exception import (
    ForbiddenException,
    NotFoundException,
    ServerInternalErrorException,
    UnauthorizedException,
)

_LOG = McpLogger.get_instance()


class _HttpClientProtocol(Protocol):
    """Structural protocol for HttpClient (avoids circular import)."""

    async def get_async(self, url: str) -> Response: ...

    async def get_async_anonymous(self, url: str) -> Response: ...

    async def post_async(self, url: str, content_type: str, body: str) -> Response: ...


class ServerApiHelper:
    """Async helper that handles URL building and error translation for SonarQube API calls."""

    def __init__(self, endpoint_params: EndpointParams, client: _HttpClientProtocol) -> None:
        # Accepts any object satisfying _HttpClientProtocol (structural subtyping).
        # Using a Protocol instead of importing HttpClient avoids circular imports.
        self._endpoint_params = endpoint_params
        self._client = client

    @property
    def organization(self) -> str | None:
        return self._endpoint_params.organization

    def is_sonarqube_cloud(self) -> bool:
        return self._endpoint_params.is_sonarqube_cloud

    # ------------------------------------------------------------------ #
    # High-level methods (raise on error)                                  #
    # ------------------------------------------------------------------ #

    async def get(self, path: str) -> Response:
        response = await self.raw_get(path)
        if not response.is_successful():
            raise self.handle_error(response)
        return response

    async def get_anonymous(self, path: str) -> Response:
        response = await self.raw_get_anonymous(path)
        if not response.is_successful():
            raise self.handle_error(response)
        return response

    async def post(self, path: str, content_type: str, body: str) -> Response:
        response = await self.raw_post(_build_url(self._endpoint_params.base_url, path), content_type, body)
        if not response.is_successful():
            raise self.handle_error(response)
        return response

    async def get_api_subdomain(self, path: str) -> Response:
        response = await self.raw_get_api_subdomain(path)
        if not response.is_successful():
            raise self.handle_error(response)
        return response

    async def post_api_subdomain(self, path: str, content_type: str, body: str) -> Response:
        response = await self.raw_post_api_subdomain(path, content_type, body)
        if not response.is_successful():
            raise self.handle_error(response)
        return response

    # ------------------------------------------------------------------ #
    # Raw methods (no error raising)                                       #
    # ------------------------------------------------------------------ #

    async def raw_get(self, relative_path: str) -> Response:
        return await self._client.get_async(_build_url(self._endpoint_params.base_url, relative_path))

    async def raw_get_anonymous(self, relative_path: str) -> Response:
        return await self._client.get_async_anonymous(_build_url(self._endpoint_params.base_url, relative_path))

    async def raw_get_api_subdomain(self, relative_path: str) -> Response:
        return await self._client.get_async(self.build_api_subdomain_url(relative_path))

    async def raw_post_api_subdomain(self, relative_path: str, content_type: str, body: str) -> Response:
        return await self._client.post_async(self.build_api_subdomain_url(relative_path), content_type, body)

    async def raw_post(self, url: str, content_type: str, body: str) -> Response:
        return await self._client.post_async(url, content_type, body)

    # ------------------------------------------------------------------ #
    # URL helpers                                                          #
    # ------------------------------------------------------------------ #

    def build_api_subdomain_url(self, relative_path: str) -> str:
        """Build URL using the API subdomain (api.sonarcloud.io / api.sonarqube.us).

        Priority:
        1. Explicit ``apiBaseUrl`` override from ``EndpointParams``.
        2. SonarQube Server → falls back to the regular endpoint.
        3. SonarQube Cloud known hosts → derive ``api.*`` subdomain.
        4. Unknown host → use base URL as-is.
        """
        if self._endpoint_params.api_base_url is not None:
            return _build_url(self._endpoint_params.api_base_url, relative_path)

        if not self._endpoint_params.is_sonarqube_cloud:
            return _build_url(self._endpoint_params.base_url, relative_path)

        base_url = self._endpoint_params.base_url
        try:
            parsed = urlparse(base_url)
            host = parsed.hostname or ""
            if host == "sonarcloud.io":
                base_url = base_url.replace(f"://{host}", "://api.sonarcloud.io", 1)
            elif host == "sonarqube.us":
                base_url = base_url.replace(f"://{host}", "://api.sonarqube.us", 1)
        except ValueError:
            pass  # Malformed base URL — use as-is
        return _build_url(base_url, relative_path)

    # ------------------------------------------------------------------ #
    # Static helpers                                                       #
    # ------------------------------------------------------------------ #

    @staticmethod
    def concat(base_url: str, relative_path: str) -> str:
        return _build_url(base_url, relative_path)

    @staticmethod
    def handle_error(response: Response) -> Exception:
        """Translate an unsuccessful HTTP response into the appropriate exception."""
        response_body = response.body_as_string()
        _LOG.debug("HTTP error - URL: %s, status: %s", response.url(), response.code())
        code = response.code()
        if code == http.HTTPStatus.UNAUTHORIZED:
            return UnauthorizedException("Not authorized. Please check server credentials.")
        if code == http.HTTPStatus.FORBIDDEN:
            json_error = _try_parse_json_error(response_body)
            return ForbiddenException(json_error if json_error is not None else "Forbidden")
        if code == http.HTTPStatus.NOT_FOUND:
            return NotFoundException(_format_failed_response(response, None))
        if code >= 500:
            return ServerInternalErrorException(_format_failed_response(response, None))
        error_msg = _try_parse_json_error(response_body)
        return IllegalStateError(_format_failed_response(response, error_msg))

    @staticmethod
    def build_api_subdomain_url_static(base_url: str, relative_path: str) -> str:
        return _build_url(base_url, relative_path)


# --------------------------------------------------------------------------- #
# Module-level helpers                                                         #
# --------------------------------------------------------------------------- #


def _build_url(base_url: str, relative_path: str) -> str:
    """Join *base_url* and *relative_path*, ensuring exactly one slash separator."""
    base = base_url.rstrip("/") + "/"
    path = relative_path.lstrip("/")
    return base + path


def _format_failed_response(response: Response, error_msg: str | None) -> str:
    suffix = f": {error_msg}" if error_msg else ""
    return f"Error {response.code()} on {response.url()}{suffix}"


def _try_parse_json_error(content: str | None) -> str | None:
    if not content or not content.strip():
        return None
    try:
        obj = json.loads(content)
        if not isinstance(obj, dict):
            return None
        errors = obj.get("errors")
        if isinstance(errors, list) and errors:
            msgs = [e.get("msg", "") for e in errors if isinstance(e, dict)]
            return ", ".join(m for m in msgs if m) or None
        msg = obj.get("message")
        if isinstance(msg, str) and msg:
            return msg
    except (json.JSONDecodeError, ValueError):
        pass
    return None


class IllegalStateError(Exception):
    """Python equivalent of Java ``IllegalStateException`` used by handle_error."""
