# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Tool base classes and ToolCategory enum.

Mirrors Java ``Tool``, ``Tool.Arguments``, ``Tool.Result`` and
``ToolCategory``.  All I/O through tools is async.
"""
from __future__ import annotations

import enum
import json
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

import orjson
from mcp.types import CallToolResult, TextContent, ToolAnnotations
from mcp.types import Tool as McpTool

from sonarqube_mcp.tools.exceptions import MissingRequiredArgumentException
from sonarqube_mcp.tools.parameters import PAGE_INDEX, PAGE_SIZE

# --------------------------------------------------------------------------- #
# ToolCategory                                                                 #
# --------------------------------------------------------------------------- #


class ToolCategory(enum.StrEnum):
    """Categories of tools that can be selectively enabled or disabled."""

    ANALYSIS = "analysis"
    COVERAGE = "coverage"
    ISSUES = "issues"
    PROJECTS = "projects"
    QUALITY_GATES = "quality-gates"
    RULES = "rules"
    SOURCES = "sources"
    DUPLICATIONS = "duplications"
    MEASURES = "measures"
    LANGUAGES = "languages"
    PORTFOLIOS = "portfolios"
    SYSTEM = "system"
    WEBHOOKS = "webhooks"
    DEPENDENCY_RISKS = "dependency-risks"
    SECURITY_HOTSPOTS = "security-hotspots"
    CAG = "cag"
    AGENTIC_READINESS = "agentic-readiness"

    @classmethod
    def from_key(cls, key: str | None) -> ToolCategory | None:
        """Return the category matching *key*, or ``None`` if not found."""
        if not key or not key.strip():
            return None
        normalised = key.strip().lower()
        for cat in cls:
            if cat.value == normalised:
                return cat
        return None

    @classmethod
    def parse_categories(cls, categories_str: str | None) -> set[ToolCategory]:
        """Parse comma-separated category keys.  Invalid keys are silently ignored."""
        if not categories_str or not categories_str.strip():
            return cls.default_enabled()
        result: set[ToolCategory] = set()
        for part in categories_str.split(","):
            cat = cls.from_key(part.strip())
            if cat is not None:
                result.add(cat)
        return result

    @classmethod
    def default_enabled(cls) -> set[ToolCategory]:
        """Return the default enabled categories when SONARQUBE_TOOLSETS is not set."""
        return {
            cls.ANALYSIS,
            cls.ISSUES,
            cls.PROJECTS,
            cls.QUALITY_GATES,
            cls.RULES,
            cls.DUPLICATIONS,
            cls.MEASURES,
            cls.SECURITY_HOTSPOTS,
            cls.DEPENDENCY_RISKS,
            cls.COVERAGE,
            cls.CAG,
            cls.AGENTIC_READINESS,
        }

    @classmethod
    def all_categories(cls) -> set[ToolCategory]:
        return set(cls)


# --------------------------------------------------------------------------- #
# Tool.Arguments                                                               #
# --------------------------------------------------------------------------- #


class _Arguments:
    """Wraps the raw ``dict[str, object]`` from an MCP call-tool request.

    Mirrors Java ``Tool.Arguments`` including all getter methods.
    """

    def __init__(
        self,
        arguments_map: dict[str, Any],
        meta_map: dict[str, Any] | None = None,
    ) -> None:
        self._map: dict[str, Any] = arguments_map
        self._meta: dict[str, Any] | None = meta_map

    def get_meta(self) -> dict[str, Any] | None:
        return self._meta

    def get_string_or_throw(self, argument_name: str) -> str:
        if argument_name not in self._map:
            raise MissingRequiredArgumentException(argument_name)
        arg = self._map[argument_name]
        if isinstance(arg, str):
            if not arg.strip():
                raise MissingRequiredArgumentException(argument_name)
            return arg
        if arg is None:
            raise MissingRequiredArgumentException(argument_name)
        return str(arg)

    def get_boolean_or_throw(self, argument_name: str) -> bool:
        if argument_name not in self._map:
            raise MissingRequiredArgumentException(argument_name)
        arg = self._map[argument_name]
        if isinstance(arg, bool):
            return arg
        if isinstance(arg, str):
            return arg.lower() == "true"
        raise MissingRequiredArgumentException(argument_name)

    def get_optional_integer(self, argument_name: str) -> int | None:
        arg = self._map.get(argument_name)
        if isinstance(arg, int) and not isinstance(arg, bool):
            return arg
        if isinstance(arg, str) and arg.strip():
            return int(arg)
        return None

    def get_optional_boolean(self, argument_name: str) -> bool | None:
        arg = self._map.get(argument_name)
        if isinstance(arg, bool):
            return arg
        if isinstance(arg, str) and arg.strip():
            return arg.lower() == "true"
        return None

    def get_optional_string(self, argument_name: str) -> str | None:
        arg = self._map.get(argument_name)
        if isinstance(arg, str):
            return arg if arg.strip() else None
        return None

    def get_project_key_with_fallback(
        self, argument_name: str, configured_default: str | None
    ) -> str:
        resolved = self.get_optional_project_key_with_fallback(argument_name, configured_default)
        if resolved is not None:
            return resolved
        raise MissingRequiredArgumentException(argument_name)

    def get_optional_project_key_with_fallback(
        self, argument_name: str, configured_default: str | None
    ) -> str | None:
        from_arg = self.get_optional_string(argument_name)
        if from_arg is not None:
            return from_arg
        if configured_default and configured_default.strip():
            return configured_default
        return None

    def get_optional_page_index(self) -> int | None:
        return self.get_optional_integer(PAGE_INDEX)

    def get_optional_page_size(self) -> int | None:
        return self.get_optional_integer(PAGE_SIZE)

    def get_page_index_or_default(self, default_value: int) -> int:
        page_index = self.get_optional_page_index()
        return page_index if page_index is not None else default_value

    def get_page_size_or_default(self, default_value: int) -> int:
        page_size = self.get_optional_page_size()
        return page_size if page_size is not None else default_value

    def get_int_or_default(self, argument_name: str, default_value: int) -> int:
        val = self.get_optional_integer(argument_name)
        return val if val is not None else default_value

    def get_string_list_or_throw(self, argument_name: str) -> list[str]:
        if argument_name not in self._map:
            raise MissingRequiredArgumentException(argument_name)
        arg = self._map[argument_name]
        if isinstance(arg, list):
            return [str(item) for item in arg]
        raise MissingRequiredArgumentException(argument_name)

    def get_optional_string_list(self, argument_name: str) -> list[str] | None:
        arg = self._map.get(argument_name)
        if not isinstance(arg, list):
            return None
        values = [str(item) for item in arg if item is not None and str(item).strip()]
        return values if values else None

    def get_optional_enum_value(self, argument_name: str, valid_values: list[str]) -> str | None:
        value = self._resolve_enum_argument_value(argument_name)
        if value is None:
            return None
        if not _is_valid_enum_value(value, valid_values):
            raise ValueError(
                f"Invalid {argument_name}: {value}. Possible values: {', '.join(valid_values)}"
            )
        return value

    def get_enum_or_throw(self, argument_name: str, valid_values: list[str]) -> str:
        value = self._resolve_enum_argument_value(argument_name)
        if value is None:
            raise MissingRequiredArgumentException(argument_name)
        if not _is_valid_enum_value(value, valid_values):
            raise ValueError(
                f"Invalid {argument_name}: {value}. Possible values: {', '.join(valid_values)}"
            )
        return value

    def get_enum_or_default(
        self, argument_name: str, valid_values: list[str], default_value: str
    ) -> str:
        value = self.get_optional_enum_value(argument_name, valid_values)
        return value if value is not None else default_value

    def get_optional_enum_list(
        self, argument_name: str, valid_values: list[str]
    ) -> list[str] | None:
        values = self.get_optional_string_list(argument_name)
        if values is not None:
            for v in values:
                if not _is_valid_enum_value(v, valid_values):
                    raise ValueError(
                        f"Invalid {argument_name}: {v}. Possible values: {', '.join(valid_values)}"
                    )
        return values

    def _resolve_enum_argument_value(self, argument_name: str) -> str | None:
        arg = self._map.get(argument_name)
        if arg is None:
            return None
        if isinstance(arg, str):
            value = arg
        elif isinstance(arg, list):
            if not arg:
                return None
            value = str(arg[0])
        else:
            value = str(arg)
        return value if value.strip() else None

    def to_map(self) -> dict[str, Any]:
        """Return a copy of the underlying arguments map."""
        return dict(self._map)


def _is_valid_enum_value(value: str, valid_values: list[str]) -> bool:
    return value in valid_values


# --------------------------------------------------------------------------- #
# Tool.Result                                                                  #
# --------------------------------------------------------------------------- #


class _Result:
    """Wraps an ``mcp.types.CallToolResult``.

    ``success`` serialises the response object to both JSON text content and
    structured content (dict).  ``failure`` wraps an error message.
    """

    @classmethod
    def success(cls, response_object: Any) -> _Result:
        """Create a successful result from a response object (pydantic model or dict)."""
        if hasattr(response_object, "model_dump"):
            # pydantic BaseModel
            structured = response_object.model_dump(exclude_none=False)
            text = response_object.model_dump_json(indent=2)
        else:
            # Fallback: use orjson serialisation
            structured = json.loads(orjson.dumps(response_object))
            text = orjson.dumps(response_object, option=orjson.OPT_INDENT_2).decode()
        return cls(
            CallToolResult(
                content=[TextContent(type="text", text=text)],
                structured_content=structured,
                is_error=False,
            )
        )

    @classmethod
    def failure(cls, error_message: str) -> _Result:
        return cls(
            CallToolResult(
                content=[TextContent(type="text", text=error_message)],
                is_error=True,
            )
        )

    def __init__(self, call_tool_result: CallToolResult) -> None:
        self._call_tool_result = call_tool_result

    def to_call_tool_result(self) -> CallToolResult:
        return self._call_tool_result

    def is_error(self) -> bool:
        return bool(self._call_tool_result.is_error)


# --------------------------------------------------------------------------- #
# Tool (ABC)                                                                   #
# --------------------------------------------------------------------------- #


class Tool(ABC):
    """Abstract base class for all MCP tools.

    Sub-classes must implement ``execute(arguments)``.
    """

    # Expose nested classes as class attributes so callers can do
    # ``Tool.Arguments`` and ``Tool.Result`` exactly as in Java.
    Arguments = _Arguments
    Result = _Result

    def __init__(self, definition: McpTool, category: ToolCategory) -> None:
        self._definition = definition
        self._category = category

    @property
    def definition(self) -> McpTool:
        return self._definition

    @property
    def category(self) -> ToolCategory:
        return self._category

    def is_enabled_for(self, ctx: Any) -> bool:
        """Return True — override for per-request feature-flag checks."""
        return True

    @abstractmethod
    async def execute(self, arguments: _Arguments) -> _Result: ...

    @staticmethod
    def resolve_file_content(
        configured_workspace_path: Path | None,
        arguments: _Arguments,
        file_path_property: str,
        file_content_property: str,
    ) -> str:
        """Read file content from the workspace, or fall back to a string argument.

        Mirrors Java ``Tool.resolveFileContent``.  Raises ``ValueError`` when
        the resolved path escapes the workspace boundary (path-traversal guard).
        """
        if configured_workspace_path is not None:
            workspace_real = configured_workspace_path.resolve()
            file_path_str = arguments.get_string_or_throw(file_path_property)
            candidate = (workspace_real / file_path_str).resolve()
            if not str(candidate).startswith(str(workspace_real)):
                raise ValueError(
                    f"filePath '{file_path_str}' resolves outside the configured "
                    f"workspace '{configured_workspace_path}'"
                )
            return candidate.read_text(encoding="utf-8")
        return arguments.get_string_or_throw(file_content_property)


# Re-export ToolAnnotations for schema_builder.py convenience
__all__ = ["Tool", "ToolAnnotations", "ToolCategory"]
