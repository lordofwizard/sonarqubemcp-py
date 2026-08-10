# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Unit tests for McpServerLaunchConfiguration.

Ported from:
  configuration/McpServerLaunchConfigurationTest.java
"""
from __future__ import annotations

import tempfile

import pytest

from sonarqube_mcp.config import (
    SONARCLOUD_IO_URL,
    McpServerLaunchConfiguration,
)
from sonarqube_mcp.tools.base import ToolCategory


def _base_env(tmp_path: str, **overrides: str) -> dict[str, str]:
    """Return a minimal valid stdio-mode environment dict."""
    env: dict[str, str] = {
        "STORAGE_PATH": tmp_path,
        "SONARQUBE_URL": "http://localhost:9000",
        "SONARQUBE_TOKEN": "test-token",
        "TELEMETRY_DISABLED": "true",
    }
    env.update(overrides)
    return env


# ---------------------------------------------------------------------------
# 1. STORAGE_PATH required
# ---------------------------------------------------------------------------


def test_storage_path_required() -> None:
    """McpServerLaunchConfiguration raises ValueError when STORAGE_PATH is absent."""
    with pytest.raises(ValueError, match="STORAGE_PATH"):
        McpServerLaunchConfiguration(
            {
                "SONARQUBE_URL": "http://localhost:9000",
                "SONARQUBE_TOKEN": "tok",
            }
        )


# ---------------------------------------------------------------------------
# 2. SONARQUBE_TOKEN required in stdio mode
# ---------------------------------------------------------------------------


def test_token_required_in_stdio_mode() -> None:
    """SONARQUBE_TOKEN must be set in stdio mode (non-HTTP)."""
    with tempfile.TemporaryDirectory() as tmp, pytest.raises(ValueError, match="SONARQUBE_TOKEN"):
        McpServerLaunchConfiguration(
            {
                "STORAGE_PATH": tmp,
                "SONARQUBE_URL": "http://localhost:9000",
                # no SONARQUBE_TOKEN
            }
        )


# ---------------------------------------------------------------------------
# 3. Deprecated SONARQUBE_CLOUD_URL still works
# ---------------------------------------------------------------------------


def test_deprecated_cloud_url_fallback() -> None:
    """SONARQUBE_CLOUD_URL is accepted when SONARQUBE_URL is absent."""
    with tempfile.TemporaryDirectory() as tmp:
        cfg = McpServerLaunchConfiguration(
            {
                "STORAGE_PATH": tmp,
                "SONARQUBE_CLOUD_URL": "https://sonarcloud.io",
                "SONARQUBE_TOKEN": "tok",
                "TELEMETRY_DISABLED": "true",
            }
        )
    assert cfg.sonarqube_url == "https://sonarcloud.io"
    assert cfg.is_sonarqube_cloud is True


# ---------------------------------------------------------------------------
# 4. Cloud detection via SONARQUBE_ORG
# ---------------------------------------------------------------------------


def test_cloud_detection_via_org() -> None:
    """Setting SONARQUBE_ORG implies SonarQube Cloud mode."""
    with tempfile.TemporaryDirectory() as tmp:
        cfg = McpServerLaunchConfiguration(
            {
                "STORAGE_PATH": tmp,
                "SONARQUBE_ORG": "my-org",
                "SONARQUBE_TOKEN": "tok",
                "TELEMETRY_DISABLED": "true",
            }
        )
    assert cfg.is_sonarqube_cloud is True
    assert cfg.sonarqube_org == "my-org"
    # URL should default to sonarcloud.io when no explicit URL
    assert cfg.sonarqube_url == SONARCLOUD_IO_URL


# ---------------------------------------------------------------------------
# 5. Cloud detection via URL
# ---------------------------------------------------------------------------


def test_cloud_detection_via_url() -> None:
    """SONARQUBE_URL pointing at sonarcloud.io is detected as Cloud."""
    with tempfile.TemporaryDirectory() as tmp:
        cfg = McpServerLaunchConfiguration(
            {
                "STORAGE_PATH": tmp,
                "SONARQUBE_URL": "https://sonarcloud.io",
                "SONARQUBE_TOKEN": "tok",
                "TELEMETRY_DISABLED": "true",
            }
        )
    assert cfg.is_sonarqube_cloud is True
    assert cfg.sonarqube_url == "https://sonarcloud.io"


# ---------------------------------------------------------------------------
# 6. Read-only mode parsing
# ---------------------------------------------------------------------------


def test_read_only_mode_false_by_default() -> None:
    """is_read_only_mode defaults to False."""
    with tempfile.TemporaryDirectory() as tmp:
        cfg = McpServerLaunchConfiguration(_base_env(tmp))
    assert cfg.is_read_only_mode is False


def test_read_only_mode_true() -> None:
    """SONARQUBE_READ_ONLY=true enables read-only mode."""
    with tempfile.TemporaryDirectory() as tmp:
        cfg = McpServerLaunchConfiguration(_base_env(tmp, SONARQUBE_READ_ONLY="true"))
    assert cfg.is_read_only_mode is True


# ---------------------------------------------------------------------------
# 7. Toolsets parsing
# ---------------------------------------------------------------------------


def test_toolsets_all_enabled_by_default() -> None:
    """When SONARQUBE_TOOLSETS is absent all categories are enabled."""
    with tempfile.TemporaryDirectory() as tmp:
        cfg = McpServerLaunchConfiguration(_base_env(tmp))
    # All non-PROJECTS categories should be in enabled_toolsets when unset
    assert ToolCategory.ISSUES in cfg.enabled_toolsets
    assert ToolCategory.RULES in cfg.enabled_toolsets


def test_toolsets_subset_parsing() -> None:
    """SONARQUBE_TOOLSETS=issues,rules enables exactly those categories."""
    with tempfile.TemporaryDirectory() as tmp:
        cfg = McpServerLaunchConfiguration(_base_env(tmp, SONARQUBE_TOOLSETS="issues,rules"))
    assert ToolCategory.ISSUES in cfg.enabled_toolsets
    assert ToolCategory.RULES in cfg.enabled_toolsets
    assert ToolCategory.SYSTEM not in cfg.enabled_toolsets


# ---------------------------------------------------------------------------
# 8. Unresolved placeholder handling
# ---------------------------------------------------------------------------


def test_unresolved_placeholder_sonarqube_token() -> None:
    """Literal '${SONARQUBE_TOKEN}' placeholder is treated as if absent."""
    with tempfile.TemporaryDirectory() as tmp, pytest.raises(ValueError, match="SONARQUBE_TOKEN"):
        McpServerLaunchConfiguration(
            {
                "STORAGE_PATH": tmp,
                "SONARQUBE_URL": "http://localhost:9000",
                "SONARQUBE_TOKEN": "${SONARQUBE_TOKEN}",
            }
        )


def test_unresolved_placeholder_org_ignored() -> None:
    """Literal '${SONARQUBE_ORG}' is ignored and org is treated as None."""
    with tempfile.TemporaryDirectory() as tmp:
        cfg = McpServerLaunchConfiguration(
            {
                "STORAGE_PATH": tmp,
                "SONARQUBE_URL": "http://localhost:9000",
                "SONARQUBE_TOKEN": "tok",
                "SONARQUBE_ORG": "${SONARQUBE_ORG}",
                "TELEMETRY_DISABLED": "true",
            }
        )
    assert cfg.sonarqube_org is None
