# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""McpJsonMappers — orjson-based JSON configuration for MCP payloads.

Mirrors Java McpJsonMappers which used Jackson with
DeserializationFeature.FAIL_ON_UNKNOWN_PROPERTIES disabled.
Here we use orjson for fast serialisation and pydantic for
deserialisation with model_config extra="ignore".
"""
from __future__ import annotations

from typing import Any

import orjson


def dumps(obj: Any) -> bytes:
    """Serialize *obj* to JSON bytes using orjson (fast path for MCP payloads)."""
    return orjson.dumps(obj)


def dumps_str(obj: Any) -> str:
    """Serialize *obj* to a JSON string."""
    return orjson.dumps(obj).decode()


def loads(data: bytes | str) -> Any:
    """Deserialize JSON bytes or string; unknown keys are silently ignored by callers."""
    return orjson.loads(data)


# Sentinel default encoder referenced by http.py
DEFAULT_ENCODER: str = "orjson"

__all__ = ["DEFAULT_ENCODER", "dumps", "dumps_str", "loads"]
