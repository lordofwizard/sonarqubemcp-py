# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""SchemaToolBuilder — fluent builder for MCP Tool definitions.

Mirrors Java ``SchemaToolBuilder`` + ``SchemaUtils``.

Key differences from Java:
* Output schema is derived via ``pydantic.TypeAdapter(cls).json_schema()``
  instead of victools ``jsonschema-generator``.
* ``$schema`` key is removed from the output to match the Java behaviour.
* JSON serialisation of response objects uses pydantic ``model_dump_json``.
"""
from __future__ import annotations

import json
from typing import Any

import orjson
from mcp.types import Tool as McpTool
from mcp.types import ToolAnnotations

_DESCRIPTION_KEY = "description"
_TYPE_KEY = "type"
_ITEMS_KEY = "items"

_ARRAY_TYPE = "array"
_BOOLEAN_TYPE = "boolean"
_NUMBER_TYPE = "number"
_OBJECT_TYPE = "object"
_STRING_TYPE = "string"

_PROJECT_KEY_DESCRIPTION = (
    "The SonarQube project key (e.g. my_project). Use search_my_sonarqube_projects when the key is unknown."
)
_OPTIONAL_PROJECT_KEY_WITH_DEFAULT_DESCRIPTION = (
    "Optional SonarQube project key (e.g. my_project). Defaults to the configured project when omitted. "
    "Use search_my_sonarqube_projects when the key is unknown."
)
_OPTIONAL_PROJECT_KEY_WITHOUT_DEFAULT_DESCRIPTION = (
    "Optional SonarQube project key (e.g. my_project). Uses organization default quality profiles when omitted. "
    "Use search_my_sonarqube_projects when the key is unknown."
)


def generate_output_schema(cls: type[Any]) -> dict[str, Any]:
    """Generate a JSON Schema dict from *cls* using pydantic.

    Removes the ``$schema`` key to match the Java implementation.
    """
    from pydantic import TypeAdapter

    adapter: TypeAdapter[Any] = TypeAdapter(cls)
    schema = adapter.json_schema()
    schema.pop("$schema", None)
    return schema


def to_structured_content(obj: Any) -> dict[str, Any]:
    """Serialise *obj* to a plain dict for MCP structured content."""
    if hasattr(obj, "model_dump"):
        result: Any = obj.model_dump(exclude_none=False)
        if isinstance(result, dict):
            return result
    raw: dict[str, Any] = json.loads(orjson.dumps(obj))
    return raw


def to_json_string(response: Any) -> str:
    """Serialise *response* to a pretty-printed JSON string."""
    if hasattr(response, "model_dump_json"):
        dumped: Any = response.model_dump_json(indent=2)
        if isinstance(dumped, str):
            return dumped
    return orjson.dumps(response, option=orjson.OPT_INDENT_2).decode()


class SchemaToolBuilder:
    """Fluent builder that constructs an ``mcp.types.Tool``.

    Usage::

        tool = (
            SchemaToolBuilder.for_output(MyResponseModel)
            .set_name("my_tool")
            .set_title("My Tool")
            .set_description("Does something useful.")
            .add_required_string_property("projectKey", "The project key.")
            .set_read_only_hint()
            .build()
        )
    """

    def __init__(self, output_schema: dict[str, Any]) -> None:
        self._properties: dict[str, Any] = {}
        self._required_properties: list[str] = []
        self._output_schema: dict[str, Any] = output_schema
        self._name: str | None = None
        self._title: str | None = None
        self._description: str | None = None
        self._is_read_only: bool = False

    @classmethod
    def for_output(cls, output_class: type[Any]) -> SchemaToolBuilder:
        """Create a builder with automatic output schema generation from *output_class*."""
        return cls(generate_output_schema(output_class))

    def set_name(self, name: str) -> SchemaToolBuilder:
        self._name = name
        return self

    def set_title(self, title: str) -> SchemaToolBuilder:
        self._title = title
        return self

    def set_description(self, description: str) -> SchemaToolBuilder:
        self._description = description
        return self

    def add_string_property(self, property_name: str, description: str) -> SchemaToolBuilder:
        self._properties[property_name] = {_TYPE_KEY: _STRING_TYPE, _DESCRIPTION_KEY: description}
        return self

    def add_required_string_property(self, property_name: str, description: str) -> SchemaToolBuilder:
        self.add_string_property(property_name, description)
        self._required_properties.append(property_name)
        return self

    def add_boolean_property(self, property_name: str, description: str) -> SchemaToolBuilder:
        self._properties[property_name] = {_TYPE_KEY: _BOOLEAN_TYPE, _DESCRIPTION_KEY: description}
        return self

    def add_number_property(self, property_name: str, description: str) -> SchemaToolBuilder:
        self._properties[property_name] = {_TYPE_KEY: _NUMBER_TYPE, _DESCRIPTION_KEY: description}
        return self

    def add_array_property(
        self, property_name: str, items_type: str, description: str
    ) -> SchemaToolBuilder:
        self._properties[property_name] = {
            _TYPE_KEY: _ARRAY_TYPE,
            _DESCRIPTION_KEY: description,
            _ITEMS_KEY: {_TYPE_KEY: items_type},
        }
        return self

    def add_enum_property(
        self, property_name: str, items: list[str], description: str
    ) -> SchemaToolBuilder:
        self._properties[property_name] = {
            _TYPE_KEY: _STRING_TYPE,
            _DESCRIPTION_KEY: description,
            "enum": list(items),
        }
        return self

    def add_required_enum_property(
        self, property_name: str, items: list[str], description: str
    ) -> SchemaToolBuilder:
        self.add_enum_property(property_name, items, description)
        self._required_properties.append(property_name)
        return self

    def add_enum_array_property(
        self, property_name: str, items: list[str], description: str
    ) -> SchemaToolBuilder:
        self._properties[property_name] = {
            _TYPE_KEY: _ARRAY_TYPE,
            _DESCRIPTION_KEY: description,
            _ITEMS_KEY: {_TYPE_KEY: _STRING_TYPE, "enum": list(items)},
        }
        return self

    def add_object_property(
        self, property_name: str, description: str
    ) -> SchemaToolBuilder:
        self._properties[property_name] = {_TYPE_KEY: _OBJECT_TYPE, _DESCRIPTION_KEY: description}
        return self

    def add_branch_and_pull_request_properties(self) -> SchemaToolBuilder:
        from sonarqube_mcp.tools.branch_pr_context import (
            BRANCH_PROPERTY,
            BRANCH_PROPERTY_DESCRIPTION,
            PULL_REQUEST_PROPERTY,
            PULL_REQUEST_PROPERTY_DESCRIPTION,
        )

        return self.add_string_property(BRANCH_PROPERTY, BRANCH_PROPERTY_DESCRIPTION).add_string_property(
            PULL_REQUEST_PROPERTY, PULL_REQUEST_PROPERTY_DESCRIPTION
        )

    def add_project_key_property(
        self, property_name: str, configured_project_key: str | None
    ) -> SchemaToolBuilder:
        """Add a project key property only when no default is configured."""
        if configured_project_key is not None:
            return self
        return self.add_required_string_property(property_name, _PROJECT_KEY_DESCRIPTION)

    def add_optional_project_key_property(
        self, property_name: str, configured_project_key: str | None
    ) -> SchemaToolBuilder:
        """Add an optional project key property (always present in schema)."""
        desc = (
            _OPTIONAL_PROJECT_KEY_WITH_DEFAULT_DESCRIPTION
            if configured_project_key is not None
            else _OPTIONAL_PROJECT_KEY_WITHOUT_DEFAULT_DESCRIPTION
        )
        return self.add_string_property(property_name, desc)

    def require(self, *property_names: str) -> SchemaToolBuilder:
        """Mark existing properties as required."""
        for name in property_names:
            if name not in self._required_properties:
                self._required_properties.append(name)
        return self

    def set_read_only_hint(self) -> SchemaToolBuilder:
        self._is_read_only = True
        return self

    def build(self) -> McpTool:
        if self._name is None or self._description is None:
            raise ValueError("Name and description must be set before building the tool.")

        # Validate that every required property exists in the schema
        missing = set(self._required_properties) - set(self._properties)
        if missing:
            raise ValueError(f"Cannot set required properties that do not exist: {missing}")

        input_schema: dict[str, Any] = {
            _TYPE_KEY: _OBJECT_TYPE,
            "properties": dict(self._properties),
            "required": list(self._required_properties),
            "additionalProperties": False,
        }

        annotations = ToolAnnotations(
            read_only_hint=self._is_read_only,
            destructive_hint=False,
            idempotent_hint=False,
            open_world_hint=True,
        )

        return McpTool(
            name=self._name,
            title=self._title,
            description=self._description,
            input_schema=input_schema,
            output_schema=self._output_schema if self._output_schema else None,
            annotations=annotations,
        )
