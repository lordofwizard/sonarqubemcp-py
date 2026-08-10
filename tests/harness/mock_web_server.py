# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""MockWebServer — thin fluent wrapper around pytest_httpserver.HTTPServer.

Mirrors the Java ``MockWebServer`` harness interface:
  - ``expect_get(path)`` / ``expect_post(path)`` → returns a ``_PendingHandler``
  - ``_PendingHandler.respond_with_json(body, status=200)`` → chainable
  - ``received_requests`` property — list of recorded request log entries
  - ``mock_web_server()`` context manager yielding a ``MockWebServer``
"""
from __future__ import annotations

import contextlib
from collections.abc import Generator
from typing import Any

from pytest_httpserver import HTTPServer


class _PendingHandler:
    """Fluent handler builder returned by expect_get / expect_post."""

    def __init__(self, handler: Any) -> None:  # handler is pytest_httpserver.RequestHandler
        self._handler = handler

    def respond_with_json(
        self,
        body: dict[str, Any] | list[Any],
        status: int = 200,
    ) -> _PendingHandler:
        """Register a JSON response for this expectation."""
        self._handler.respond_with_json(body, status=status)
        return self


class MockWebServer:
    """Fluent wrapper around ``pytest_httpserver.HTTPServer``.

    Provides an API that mirrors the Java ``MockWebServer`` harness while
    delegating all real HTTP serving to ``pytest_httpserver``.
    """

    def __init__(self) -> None:
        self._server = HTTPServer()
        self._server.start()

    # ------------------------------------------------------------------
    # Fluent expectation API
    # ------------------------------------------------------------------

    def expect_get(self, path: str) -> _PendingHandler:
        """Expect a GET request on *path* and return a pending handler."""
        return _PendingHandler(self._server.expect_request(path, method="GET"))

    def expect_post(self, path: str) -> _PendingHandler:
        """Expect a POST request on *path* and return a pending handler."""
        return _PendingHandler(self._server.expect_request(path, method="POST"))

    # ------------------------------------------------------------------
    # Accessors
    # ------------------------------------------------------------------

    @property
    def url(self) -> str:
        """Base URL of the embedded server (``http://127.0.0.1:<port>``)."""
        return self._server.url_for("").rstrip("/")

    @property
    def received_requests(self) -> list[Any]:
        """Return the raw request log recorded by pytest_httpserver."""
        return list(self._server.log)

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def stop(self) -> None:
        """Stop the embedded HTTP server."""
        self._server.stop()

    def clear(self) -> None:
        """Clear all registered handlers and the request log."""
        self._server.clear()


@contextlib.contextmanager
def mock_web_server() -> Generator[MockWebServer, None, None]:
    """Context manager that yields a started ``MockWebServer`` and stops it on exit."""
    server = MockWebServer()
    try:
        yield server
    finally:
        server.stop()


__all__ = ["MockWebServer", "mock_web_server"]
