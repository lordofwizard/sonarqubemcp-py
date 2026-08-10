# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
from __future__ import annotations

from dataclasses import dataclass, field
from urllib.parse import quote


@dataclass
class UrlBuilder:
    """Builds a URL by appending query parameters to a base path.

    Mirrors the Java ``UrlBuilder`` with method chaining (returns ``self``).
    Multiple values for the same parameter name are joined with commas,
    matching the Java implementation.
    """

    _path: str
    _parameters: list[_QueryParam] = field(default_factory=list, init=False, repr=False)

    def __init__(self, path: str) -> None:
        self._path = path
        self._parameters = []

    def add_param(
        self,
        name: str,
        value: str | int | bool | list[str] | None,
    ) -> UrlBuilder:
        """Add a query parameter.  ``None`` / empty-list values are silently skipped."""
        if value is None:
            return self
        if isinstance(value, list):
            if value:
                self._parameters.append(_QueryParam(name, [str(v) for v in value]))
        elif isinstance(value, bool):
            # bool must be checked before int (bool is a subclass of int)
            self._parameters.append(_QueryParam(name, [str(value).lower()]))
        elif isinstance(value, int):
            self._parameters.append(_QueryParam(name, [str(value)]))
        else:
            self._parameters.append(_QueryParam(name, [value]))
        return self

    def build(self) -> str:
        """Return the assembled URL string."""
        url = self._path
        leading_char = "?"
        for param in self._parameters:
            encoded_name = _url_encode(param.name)
            encoded_values = ",".join(_url_encode(v) for v in param.values)
            url += f"{leading_char}{encoded_name}={encoded_values}"
            leading_char = "&"
        return url


def _url_encode(value: str) -> str:
    # Java's URLEncoder encodes space as '+', quote_plus matches that behaviour.
    return quote(value, safe="")


@dataclass(frozen=True)
class _QueryParam:
    name: str
    values: list[str]
