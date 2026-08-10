# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""PluginsSynchronizer — downloads and validates SonarQube analyzer plugins.

Ported from plugins/PluginsSynchronizer.java.
"""
from __future__ import annotations

import hashlib
import logging
from pathlib import Path

from sonarqube_mcp.analysis.language_utils import SUPPORTED_LANGUAGES_BY_PLUGIN_KEY
from sonarqube_mcp.serverapi.plugins.responses import Plugin
from sonarqube_mcp.serverapi.server_api import ServerApi
from sonarqube_mcp.slcore.analyzers import AnalyzersAndLanguagesEnabled

logger = logging.getLogger(__name__)


class PluginsSynchronizer:
    """Downloads, validates, and tracks locally-cached SonarQube analyzer plugins.

    Constructor: ``PluginsSynchronizer(server_api, storage_path)``
    The plugins are stored under ``storage_path / "plugins"``.
    """

    def __init__(self, server_api: ServerApi, storage_path: Path) -> None:
        self._server_api = server_api
        self._plugins_path = storage_path / "plugins"

    async def synchronize_analyzers(self) -> AnalyzersAndLanguagesEnabled:
        """Download missing plugins, clean stale ones, return enabled set."""
        server_plugins = (await self._server_api.plugins_api().get_installed()).plugins
        await self._download_missing_plugins(server_plugins)
        self._cleanup_unknown_plugins(server_plugins)
        return self._list_local_plugins(server_plugins)

    # ------------------------------------------------------------------ #
    # Download                                                             #
    # ------------------------------------------------------------------ #

    async def _download_missing_plugins(self, server_plugins: list[Plugin]) -> None:
        self._plugins_path.mkdir(parents=True, exist_ok=True)
        for plugin in server_plugins:
            try:
                if self._should_download(plugin):
                    local_path = self._resolve_plugin_path(plugin.filename)
                    await self._download_plugin(plugin.key, local_path, plugin.hash)
            except Exception as exc:  # noqa: BLE001
                logger.error("Failed to download plugin '%s': %s", plugin.key, exc)

    def _should_download(self, plugin: Plugin) -> bool:
        if not plugin.sonar_lint_supported or plugin.key not in SUPPORTED_LANGUAGES_BY_PLUGIN_KEY:
            return False
        local_path = self._resolve_plugin_path(plugin.filename)
        if not local_path.exists():
            return True
        expected_hash = plugin.hash
        if not expected_hash or not expected_hash.strip():
            return True
        try:
            return expected_hash.casefold() != _compute_md5_hex(local_path).casefold()
        except OSError:
            return True

    async def _download_plugin(
        self, plugin_key: str, local_path: Path, expected_hash: str
    ) -> None:
        response = await self._server_api.plugins_api().download_plugin(plugin_key)
        if not response.is_successful():
            raise IllegalStateError(
                f"Failed to download plugin '{plugin_key}': HTTP status {response.code()}"
            )
        data = response.body_as_stream().read()
        local_path.write_bytes(data)
        _verify_downloaded_plugin_hash(plugin_key, local_path, expected_hash)
        logger.info(
            "Successfully downloaded plugin '%s' to %s", plugin_key, local_path
        )

    # ------------------------------------------------------------------ #
    # Cleanup                                                              #
    # ------------------------------------------------------------------ #

    def _cleanup_unknown_plugins(self, server_plugins: list[Plugin]) -> None:
        supported_server_filenames: set[str] = set()
        for plugin in server_plugins:
            if plugin.key in SUPPORTED_LANGUAGES_BY_PLUGIN_KEY:
                fn = self._safe_plugin_filename(plugin)
                if fn is not None:
                    supported_server_filenames.add(fn)
        if not self._plugins_path.exists():
            return
        try:
            for local_file in self._plugins_path.glob("*.jar"):
                if local_file.name not in supported_server_filenames:
                    _delete_unknown_plugin(local_file)
        except OSError as exc:
            raise IllegalStateError(f"Error during cleanup of unknown plugins: {exc}") from exc

    # ------------------------------------------------------------------ #
    # List local                                                           #
    # ------------------------------------------------------------------ #

    def _list_local_plugins(
        self, server_plugins: list[Plugin]
    ) -> AnalyzersAndLanguagesEnabled:
        plugin_paths: set[Path] = set()
        enabled_languages: set[str] = set()
        for plugin in server_plugins:
            if plugin.sonar_lint_supported and plugin.key in SUPPORTED_LANGUAGES_BY_PLUGIN_KEY:
                try:
                    plugin_path = self._resolve_plugin_path(plugin.filename)
                    if plugin_path.exists():
                        plugin_paths.add(plugin_path)
                        enabled_languages.update(
                            SUPPORTED_LANGUAGES_BY_PLUGIN_KEY[plugin.key]
                        )
                except Exception as exc:  # noqa: BLE001
                    logger.error(
                        "Skipping plugin '%s' due to invalid filename: %s",
                        plugin.key,
                        exc,
                    )
        logger.info(
            "Found %d plugins, enabled languages: %s",
            len(plugin_paths),
            enabled_languages,
        )
        return AnalyzersAndLanguagesEnabled(
            plugin_paths=frozenset(plugin_paths),
            enabled_languages=frozenset(enabled_languages),
        )

    # ------------------------------------------------------------------ #
    # Path helpers                                                         #
    # ------------------------------------------------------------------ #

    def _resolve_plugin_path(self, filename: str) -> Path:
        """Resolve and validate a plugin filename against the plugins directory.

        Raises ``IllegalStateError`` on path-traversal or backslash attempts.
        """
        if Path(filename).is_absolute() or "\\" in filename:
            raise IllegalStateError(
                f"Invalid plugin filename '{filename}': must be a simple file name"
            )
        normalized_plugins_path = self._plugins_path.resolve()
        candidate = (self._plugins_path / filename).resolve()
        if not str(candidate).startswith(str(normalized_plugins_path)):
            raise IllegalStateError(
                f"Invalid plugin filename '{filename}': resolves outside the plugins directory"
            )
        if filename != candidate.name:
            raise IllegalStateError(
                f"Invalid plugin filename '{filename}': must be a simple file name"
            )
        return candidate

    def _safe_plugin_filename(self, plugin: Plugin) -> str | None:
        try:
            return self._resolve_plugin_path(plugin.filename).name
        except Exception as exc:  # noqa: BLE001
            logger.error(
                "Skipping plugin '%s' during cleanup due to invalid filename: %s",
                plugin.key,
                exc,
            )
            return None


# ------------------------------------------------------------------ #
# Module-level helpers                                                 #
# ------------------------------------------------------------------ #


class IllegalStateError(RuntimeError):
    """Mirrors Java ``IllegalStateException`` for plugin sync errors."""


def _compute_md5_hex(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _verify_downloaded_plugin_hash(
    plugin_key: str, local_path: Path, expected_hash: str
) -> None:
    try:
        actual_hash = _compute_md5_hex(local_path)
        if expected_hash.casefold() != actual_hash.casefold():
            _delete_plugin_file_quietly(local_path)
            raise IllegalStateError(
                f"Plugin '{plugin_key}' hash mismatch: expected {expected_hash}, got {actual_hash}"
            )
    except OSError as exc:
        _delete_plugin_file_quietly(local_path)
        raise IllegalStateError(
            f"Failed to verify hash for plugin '{plugin_key}'"
        ) from exc


def _delete_plugin_file_quietly(path: Path) -> None:
    try:
        path.unlink(missing_ok=True)
    except OSError as exc:
        logger.error("Failed to delete invalid plugin file %s: %s", path, exc)


def _delete_unknown_plugin(local_file: Path) -> None:
    try:
        local_file.unlink()
        logger.info("Removed unknown plugin file: %s", local_file)
    except OSError as exc:
        raise IllegalStateError(
            f"Failed to remove unknown plugin file: {exc}"
        ) from exc


__all__ = ["PluginsSynchronizer"]
