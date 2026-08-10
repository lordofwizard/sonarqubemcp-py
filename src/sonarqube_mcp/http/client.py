# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Async HTTP client wrappers replacing Apache HttpClient 5.

All HTTP methods are ``async def``.  Callers (ServerApiHelper, tools) must
``await`` them directly — no ``join()`` shim is needed.

Design notes
------------
* ``Response`` is an async context manager so callers can use
  ``async with client.get_async(url) as r:`` but also call it without the
  context manager (the underlying httpx response is already fully-buffered
  for non-streaming requests, so explicit close is a no-op).
* ``RedirectInterceptor`` — the Java interceptor rewrites 301/302/303 to
  307/308 on POST so Apache does not convert the POST to a GET.  httpx
  already preserves the method for 307/308 redirects; for 301/302/303 on
  POST we replicate the same rewrite via an ``event_hooks["response"]``
  hook.  Authorization-header stripping on cross-host redirects is handled
  automatically by httpx when the ``follow_redirects=True`` default is in
  use (httpx strips sensitive headers on cross-origin redirects by default).
* SOCKS proxy support from Java system properties is kept for parity.
"""
from __future__ import annotations

import io
import os
import sys
from abc import ABC, abstractmethod
from typing import Self

import certifi
import httpx

from sonarqube_mcp.logging import McpLogger

_LOG = McpLogger.get_instance()

JSON_CONTENT_TYPE = "application/json; charset=utf-8"


# --------------------------------------------------------------------------- #
# Response                                                                     #
# --------------------------------------------------------------------------- #


class Response:
    """Wraps an ``httpx.Response`` and mirrors ``HttpClient.Response``.

    Fully-buffered: ``body_as_string()`` and ``body_as_stream()`` always work
    after the request completes (no streaming required).
    """

    def __init__(self, url: str, response: httpx.Response) -> None:
        self._url = url
        self._response = response

    def code(self) -> int:
        return self._response.status_code

    def is_successful(self) -> bool:
        return 200 <= self._response.status_code < 300

    def body_as_string(self) -> str:
        return self._response.text

    def body_as_stream(self) -> io.BytesIO:
        return io.BytesIO(self._response.content)

    def url(self) -> str:
        return self._url

    def close(self) -> None:
        # httpx responses are buffered; nothing to release.
        pass

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *_: object) -> None:
        self.close()


# --------------------------------------------------------------------------- #
# HttpClient (abstract base)                                                   #
# --------------------------------------------------------------------------- #


class HttpClient(ABC):
    """Abstract HTTP client matching the Java ``HttpClient`` interface."""

    @abstractmethod
    async def get_async(self, url: str) -> Response: ...

    @abstractmethod
    async def get_async_anonymous(self, url: str) -> Response: ...

    @abstractmethod
    async def post_async(self, url: str, content_type: str, body: str) -> Response: ...


# --------------------------------------------------------------------------- #
# Redirect interceptor hook                                                    #
# --------------------------------------------------------------------------- #


def _redirect_interceptor(response: httpx.Response) -> None:
    """Rewrite 301/302/303 → 307/308 on POST requests so httpx keeps the method.

    httpx already sends the right method for 307/308; this hook handles the
    remaining codes that would normally trigger a GET conversion.
    """
    request = response.request
    if request is None:
        return
    if request.method.upper() != "POST":
        return
    code = response.status_code
    if code == 301:
        response.status_code = 308  # Permanent Redirect (keeps method)
    elif code in (302, 303):
        response.status_code = 307  # Temporary Redirect (keeps method)


# --------------------------------------------------------------------------- #
# HttpClientAdapter                                                            #
# --------------------------------------------------------------------------- #


class HttpClientAdapter(HttpClient):
    """Wraps a shared ``httpx.AsyncClient`` and injects auth/special headers.

    Parameters
    ----------
    http_client:
        The shared underlying httpx async client.
    token:
        Bearer token; ``None`` means anonymous.
    is_bridge_client:
        When ``True``, adds ``Host: localhost`` and ``Origin: http://localhost``
        on every request (required by the SonarQube for IDE bridge).
    api_key:
        When set, adds an ``x-api-key`` header (used for analytics).
    """

    _AUTHORIZATION_HEADER = "Authorization"
    _HOST_HEADER = "Host"
    _ORIGIN_HEADER = "Origin"
    _X_API_KEY_HEADER = "x-api-key"
    _LOCALHOST = "localhost"
    _LOCALHOST_ORIGIN = "http://localhost"

    def __init__(
        self,
        http_client: httpx.AsyncClient,
        token: str | None = None,
        is_bridge_client: bool = False,
        api_key: str | None = None,
    ) -> None:
        self._client = http_client
        self._token = token
        self._is_bridge_client = is_bridge_client
        self._api_key = api_key

    def _base_headers(self, include_auth: bool) -> dict[str, str]:
        headers: dict[str, str] = {}
        if include_auth and self._token:
            headers[self._AUTHORIZATION_HEADER] = f"Bearer {self._token}"
        if self._api_key:
            headers[self._X_API_KEY_HEADER] = self._api_key
        if self._is_bridge_client:
            headers[self._HOST_HEADER] = self._LOCALHOST
            headers[self._ORIGIN_HEADER] = self._LOCALHOST_ORIGIN
        return headers

    async def get_async(self, url: str) -> Response:
        headers = self._base_headers(include_auth=True)
        r = await self._client.get(url, headers=headers)
        return Response(url, r)

    async def get_async_anonymous(self, url: str) -> Response:
        headers = self._base_headers(include_auth=False)
        r = await self._client.get(url, headers=headers)
        return Response(url, r)

    async def post_async(self, url: str, content_type: str, body: str) -> Response:
        headers = self._base_headers(include_auth=True)
        headers["Content-Type"] = content_type
        r = await self._client.post(url, content=body.encode(), headers=headers)
        return Response(url, r)


# --------------------------------------------------------------------------- #
# HttpClientProvider                                                           #
# --------------------------------------------------------------------------- #


class HttpClientProvider:
    """Constructs and manages the shared ``httpx.AsyncClient``.

    Replaces the Java ``HttpClientProvider`` (Apache HC5 + sslcontext-kickstart).

    * Uses ``certifi`` as the trust store (cross-platform; matches Java's
      ``withDefaultTrustMaterial``).
    * Forces HTTP/1.1 — SonarQube does not support HTTP/2.
    * System proxy env-vars (``HTTP_PROXY``, ``HTTPS_PROXY``, ``NO_PROXY``) are
      picked up automatically by httpx.
    * SOCKS proxy via ``socksProxyHost`` / ``socksProxyPort`` Java system
      properties is NOT supported in the Python port; use the standard
      ``ALL_PROXY=socks5://…`` env var instead.
    """

    def __init__(self, user_agent: str) -> None:
        self._user_agent = user_agent
        self._ssl_context = httpx.create_ssl_context()
        # Load certifi CA bundle (equivalent to Java's withDefaultTrustMaterial)
        self._ssl_context.load_verify_locations(certifi.where())
        self._http_client = self._build_client()
        self._ssl_protocol = "TLS"
        self._proxy_info = self._detect_proxy_info()

    def _build_client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            verify=self._ssl_context,
            http2=False,  # Force HTTP/1.1; SonarQube does not support HTTP/2
            headers={"User-Agent": self._user_agent},
            follow_redirects=True,
            event_hooks={"response": [_redirect_interceptor]},
            timeout=httpx.Timeout(60.0),
        )

    @staticmethod
    def _detect_proxy_info() -> str:
        for var in ("HTTPS_PROXY", "HTTP_PROXY", "ALL_PROXY"):
            val = os.environ.get(var) or os.environ.get(var.lower())
            if val:
                return val
        return "none"

    def get_http_client(self, token: str) -> HttpClient:
        """Return a client that sends ``Authorization: Bearer <token>``."""
        return HttpClientAdapter(self._http_client, token=token)

    def get_anonymous_http_client(self) -> HttpClient:
        """Return a client that sends no authentication headers."""
        return HttpClientAdapter(self._http_client, token=None)

    def get_http_client_for_bridge(self) -> HttpClient:
        """Return a client for the SonarQube for IDE bridge (adds localhost headers)."""
        return HttpClientAdapter(self._http_client, token=None, is_bridge_client=True)

    def get_http_client_for_analytics(self, api_key: str) -> HttpClient:
        """Return a client that sends an ``x-api-key`` header for analytics."""
        return HttpClientAdapter(self._http_client, token=None, api_key=api_key)

    async def shutdown(self) -> None:
        """Close the underlying httpx client and release connections."""
        await self._http_client.aclose()

    def log_connection_settings(self) -> None:
        """Log SSL/proxy configuration at DEBUG level."""
        from sonarqube_mcp.logging import is_debug_enabled

        if not is_debug_enabled():
            return
        _LOG.debug("SSL/TLS - OS: %s", sys.platform)
        _LOG.debug("SSL/TLS configured - trusted store: certifi")
        _LOG.debug("Proxy info: %s", self._proxy_info)
        _LOG.debug("HTTP client user agent: %s", self._user_agent)
