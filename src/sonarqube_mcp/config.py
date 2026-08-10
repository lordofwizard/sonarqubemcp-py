# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""McpServerLaunchConfiguration — faithful port of the Java configuration class.

All environment-variable names are preserved verbatim (no ``env_prefix``).
The class reads from ``os.environ`` (and falls back to the supplied mapping
for test overrides), matching the Java ``getValueViaEnvOrPropertyOrDefault``
which checked env → system property → default.  System-property fallback is
omitted in Python (no equivalent concept) — env vars are the sole source.
"""
from __future__ import annotations

import os
import socket
import uuid
from collections.abc import Callable
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import urlparse

if TYPE_CHECKING:
    from sonarqube_mcp.authentication.auth_mode import AuthMode
    from sonarqube_mcp.tools.base import ToolCategory

_APP_NAME = "SonarQube MCP Server"

SONARCLOUD_IO_URL = "https://sonarcloud.io"
SONARQUBE_US_URL = "https://sonarqube.us"

_STORAGE_PATH = "STORAGE_PATH"
_SONARQUBE_CLOUD_URL = "SONARQUBE_CLOUD_URL"  # deprecated
_SONARQUBE_URL = "SONARQUBE_URL"
SONARQUBE_ORG = "SONARQUBE_ORG"
SONARQUBE_TOKEN = "SONARQUBE_TOKEN"
_SONARQUBE_IDE_PORT_ENV = "SONARQUBE_IDE_PORT"
_TELEMETRY_DISABLED = "TELEMETRY_DISABLED"
SONARQUBE_TOOLSETS = "SONARQUBE_TOOLSETS"
SONARQUBE_READ_ONLY = "SONARQUBE_READ_ONLY"
SONARQUBE_PROJECT_KEY = "SONARQUBE_PROJECT_KEY"
MCP_WORKSPACE_PATH = "/app/mcp-workspace"
MCP_WORKSPACE_PATH_OVERRIDE_PROPERTY = "sonarqube.mcp.workspace.path"
_SONARQUBE_LOG_TO_FILE_DISABLED = "SONARQUBE_LOG_TO_FILE_DISABLED"
_SONARQUBE_IS_CLOUD = "SONARQUBE_IS_CLOUD"
_SONARQUBE_CLOUD_API_URL = "SONARQUBE_CLOUD_API_URL"
_SONARQUBE_TRANSPORT = "SONARQUBE_TRANSPORT"
_SONARQUBE_HTTP_PORT = "SONARQUBE_HTTP_PORT"
_SONARQUBE_HTTP_HOST = "SONARQUBE_HTTP_HOST"
_SONARQUBE_HTTP_ALLOWED_ORIGINS = "SONARQUBE_HTTP_ALLOWED_ORIGINS"
_SONARQUBE_HTTPS_KEYSTORE_PATH = "SONARQUBE_HTTPS_KEYSTORE_PATH"
_SONARQUBE_HTTPS_KEYSTORE_PASSWORD = "SONARQUBE_HTTPS_KEYSTORE_PASSWORD"
_SONARQUBE_HTTPS_KEYSTORE_TYPE = "SONARQUBE_HTTPS_KEYSTORE_TYPE"
_SONARQUBE_HTTPS_TRUSTSTORE_PATH = "SONARQUBE_HTTPS_TRUSTSTORE_PATH"
_SONARQUBE_HTTPS_TRUSTSTORE_PASSWORD = "SONARQUBE_HTTPS_TRUSTSTORE_PASSWORD"
_SONARQUBE_HTTPS_TRUSTSTORE_TYPE = "SONARQUBE_HTTPS_TRUSTSTORE_TYPE"
_DEFAULT_KEYSTORE_PASSWORD = "sonarlint"
_DEFAULT_KEYSTORE_TYPE = "PKCS12"
_DEFAULT_KEYSTORE_PATH = "/etc/ssl/mcp/keystore.p12"
_DEFAULT_TRUSTSTORE_PATH = "/etc/ssl/mcp/truststore.p12"
_SONARQUBE_HTTP_AUTH_MODE = "SONARQUBE_HTTP_AUTH_MODE"
_SONARQUBE_MCP_IN_CONTAINER = "SONARQUBE_MCP_IN_CONTAINER"


def _fetch_app_version() -> str:
    """Read version from package metadata, env var, then fall back to dev build."""
    try:
        return version("sonarqube-mcp-server")
    except PackageNotFoundError:
        pass
    env_ver = os.environ.get("SONARQUBE_MCP_VERSION")
    if env_ver:
        return env_ver
    return "0.0.0-dev"


def _is_sonarqube_cloud_url(url: str | None) -> bool:
    """Return True when *url* points to a SonarQube Cloud instance."""
    if url is None:
        return False
    try:
        host = urlparse(url).hostname or ""
        return host in ("sonarcloud.io", "sonarqube.us") or host.endswith(
            (".sonarcloud.io", ".sonarqube.us")
        )
    except OSError:
        return False


def _resolve_host_machine_address() -> str:
    """Try host.docker.internal (Docker on Windows/macOS), fall back to localhost."""
    try:
        socket.gethostbyname("host.docker.internal")
        return "host.docker.internal"
    except OSError:
        return "localhost"


def _is_null_or_blank(value: str | None) -> bool:
    return value is None or not value.strip()


def _ignore_unresolved_placeholder(value: str | None, env_name: str) -> str | None:
    """Return ``None`` when *value* is the literal ``${env_name}`` placeholder."""
    return None if value == f"${{{env_name}}}" else value


def _parse_port_value(port_str: str | None) -> int | None:
    if _is_null_or_blank(port_str):
        return None
    try:
        port = int(port_str)  # type: ignore[arg-type]
    except ValueError as e:
        raise ValueError(f"Invalid SONARQUBE_IDE_PORT value: {port_str}") from e
    if port < 64120 or port > 64130:
        raise ValueError(f"SONARQUBE_IDE_PORT value must be between 64120 and 64130, got: {port}")
    return port


def _parse_http_port_value(port_str: str | None) -> int:
    if _is_null_or_blank(port_str):
        return 8080
    try:
        port = int(port_str)  # type: ignore[arg-type]
    except ValueError as e:
        raise ValueError(f"Invalid SONARQUBE_HTTP_PORT value: {port_str}") from e
    if port < 1024 or port > 65535:
        raise ValueError(
            f"SONARQUBE_HTTP_PORT value must be between 1024 and 65535 (unprivileged ports only), got: {port}"
        )
    return port


def _parse_allowed_origins(raw_value: str | None) -> list[str]:
    if raw_value is None or not raw_value.strip():
        return []
    return [s.strip() for s in raw_value.split(",") if s.strip()]


class McpServerLaunchConfiguration:
    """Faithful port of the Java ``McpServerLaunchConfiguration``.

    Reads configuration from *environment* (a ``dict[str, str]``).  When
    *environment* is ``None``, ``os.environ`` is used — the normal production
    path.  Passing an explicit mapping makes unit testing straightforward.
    """

    # Import here to avoid circular import at module level; ToolCategory is in
    # tools.base which itself imports nothing from config.
    def __init__(self, environment: dict[str, str] | None = None) -> None:
        from sonarqube_mcp.tools.base import ToolCategory

        env = environment if environment is not None else dict(os.environ)

        def _get(key: str, default: str | None = None) -> str | None:
            val = env.get(key)
            if _is_null_or_blank(val):
                val = default
            return val

        # ------------------------------------------------------------------ #
        # Storage path                                                         #
        # ------------------------------------------------------------------ #
        storage_path_str = _get(_STORAGE_PATH)
        if storage_path_str is None:
            raise ValueError("STORAGE_PATH environment variable or property must be set")
        self.storage_path: Path = Path(storage_path_str)

        self.host_machine_address: str = _resolve_host_machine_address()

        # ------------------------------------------------------------------ #
        # Transport                                                            #
        # ------------------------------------------------------------------ #
        transport_mode = (_get(_SONARQUBE_TRANSPORT) or "").lower()
        self.is_http_enabled: bool = transport_mode in ("http", "https")
        self.is_https_enabled: bool = transport_mode == "https"

        # ------------------------------------------------------------------ #
        # SonarQube connection                                                 #
        # ------------------------------------------------------------------ #
        self.sonarqube_org: str | None = _ignore_unresolved_placeholder(
            _get(SONARQUBE_ORG), SONARQUBE_ORG
        )
        sonarqube_url_from_env = _ignore_unresolved_placeholder(_get(_SONARQUBE_URL), _SONARQUBE_URL)

        # Backward-compat: deprecated SONARQUBE_CLOUD_URL
        deprecated_cloud_url = _get(_SONARQUBE_CLOUD_URL)
        if deprecated_cloud_url is not None and sonarqube_url_from_env is None:
            sonarqube_url_from_env = deprecated_cloud_url

        force_sonarqube_cloud = (_get(_SONARQUBE_IS_CLOUD) or "false").lower() == "true"

        _validate_stdio_configuration(self.is_http_enabled, sonarqube_url_from_env, self.sonarqube_org)

        self.is_sonarqube_cloud: bool = _resolve_sonarqube_cloud(
            force_sonarqube_cloud, self.sonarqube_org, sonarqube_url_from_env, self.is_http_enabled
        )
        self.sonarqube_url: str = _resolve_url(self.is_sonarqube_cloud, sonarqube_url_from_env)
        self.sonarqube_cloud_api_url: str | None = _get(_SONARQUBE_CLOUD_API_URL)

        self.sonarqube_token: str | None = _ignore_unresolved_placeholder(
            _get(SONARQUBE_TOKEN), SONARQUBE_TOKEN
        )
        if self.sonarqube_token is None and not self.is_http_enabled:
            raise ValueError("SONARQUBE_TOKEN environment variable or property must be set")

        self.sonarqube_ide_port: int | None = _parse_port_value(_get(_SONARQUBE_IDE_PORT_ENV))

        # ------------------------------------------------------------------ #
        # Versioning / user-agent                                              #
        # ------------------------------------------------------------------ #
        self.app_version: str = _fetch_app_version()
        self.user_agent: str = f"{_APP_NAME} {self.app_version}"

        # ------------------------------------------------------------------ #
        # Telemetry                                                            #
        # ------------------------------------------------------------------ #
        self.is_telemetry_enabled: bool = (_get(_TELEMETRY_DISABLED) or "false").lower() != "true"

        # ------------------------------------------------------------------ #
        # HTTP server                                                          #
        # ------------------------------------------------------------------ #
        self.http_port: int = _parse_http_port_value(_get(_SONARQUBE_HTTP_PORT))
        self.http_host: str = _get(_SONARQUBE_HTTP_HOST) or "127.0.0.1"

        keystore_path_str = _get(_SONARQUBE_HTTPS_KEYSTORE_PATH) or _DEFAULT_KEYSTORE_PATH
        self.https_keystore_path: Path = Path(keystore_path_str)
        self.https_keystore_password: str = _get(_SONARQUBE_HTTPS_KEYSTORE_PASSWORD) or _DEFAULT_KEYSTORE_PASSWORD
        self.https_keystore_type: str = _get(_SONARQUBE_HTTPS_KEYSTORE_TYPE) or _DEFAULT_KEYSTORE_TYPE

        truststore_path_str = _get(_SONARQUBE_HTTPS_TRUSTSTORE_PATH) or _DEFAULT_TRUSTSTORE_PATH
        self.https_truststore_path: Path = Path(truststore_path_str)
        self.https_truststore_password: str = (
            _get(_SONARQUBE_HTTPS_TRUSTSTORE_PASSWORD) or _DEFAULT_KEYSTORE_PASSWORD
        )
        self.https_truststore_type: str = _get(_SONARQUBE_HTTPS_TRUSTSTORE_TYPE) or _DEFAULT_KEYSTORE_TYPE

        self.auth_mode: AuthMode | None = self._parse_auth_mode(_get, env)
        self.http_allowed_origins: list[str] = _parse_allowed_origins(_get(_SONARQUBE_HTTP_ALLOWED_ORIGINS))

        # ------------------------------------------------------------------ #
        # Tool categories                                                      #
        # ------------------------------------------------------------------ #
        toolsets_str = _get(SONARQUBE_TOOLSETS)
        self.enabled_toolsets: set[ToolCategory] = ToolCategory.parse_categories(toolsets_str)
        self.is_read_only_mode: bool = (_get(SONARQUBE_READ_ONLY) or "false").lower() == "true"
        self.sonarqube_project_key: str | None = _get(SONARQUBE_PROJECT_KEY)

        # ------------------------------------------------------------------ #
        # Workspace                                                            #
        # ------------------------------------------------------------------ #
        self.workspace_path: Path | None = _resolve_workspace_path()

        # ------------------------------------------------------------------ #
        # Logging / container flags                                            #
        # ------------------------------------------------------------------ #
        self.is_file_logging_disabled: bool = (
            (_get(_SONARQUBE_LOG_TO_FILE_DISABLED) or "false").lower() == "true"
        )
        self.is_running_in_container: bool = (
            (_get(_SONARQUBE_MCP_IN_CONTAINER) or "false").lower() == "true"
        )

        self.mcp_server_id: str = str(uuid.uuid4())

    # ---------------------------------------------------------------------- #
    # Public helpers                                                           #
    # ---------------------------------------------------------------------- #

    @property
    def log_file_path(self) -> Path:
        return self.storage_path / "logs" / "mcp.log"

    @property
    def app_name(self) -> str:
        return _APP_NAME

    def is_tool_category_enabled(self, category: ToolCategory) -> bool:
        """Return True when *category* is enabled.

        PROJECTS is always enabled; otherwise the enabled_toolsets set governs.
        Mirrors Java ``isToolCategoryEnabled``.
        """
        from sonarqube_mcp.tools.base import ToolCategory

        if category == ToolCategory.PROJECTS:
            return True
        return category in self.enabled_toolsets

    @staticmethod
    def is_sonarqube_cloud_url(url: str | None) -> bool:
        return _is_sonarqube_cloud_url(url)

    # ---------------------------------------------------------------------- #
    # Private helpers                                                          #
    # ---------------------------------------------------------------------- #

    def _parse_auth_mode(
        self, _get: Callable[[str, str | None], str | None], _env: dict[str, str]
    ) -> AuthMode | None:
        from sonarqube_mcp.authentication.auth_mode import AuthMode

        if self.is_http_enabled:
            auth_mode_str = _get(_SONARQUBE_HTTP_AUTH_MODE, None) or "TOKEN"
            return AuthMode.from_string(auth_mode_str)
        return None


# --------------------------------------------------------------------------- #
# Module-level helpers                                                         #
# --------------------------------------------------------------------------- #

def _validate_stdio_configuration(
    is_http_enabled: bool,
    url: str | None,
    org: str | None,
) -> None:
    if not is_http_enabled and url is None and org is None:
        raise ValueError(
            "SONARQUBE_URL or SONARQUBE_ORG must be set. "
            "Set SONARQUBE_URL to your SonarQube Server URL or SonarQube Cloud URL, "
            "or set SONARQUBE_ORG to connect to SonarQube Cloud."
        )


def _resolve_sonarqube_cloud(
    force_sonarqube_cloud: bool,
    org: str | None,
    url: str | None,
    is_http_enabled: bool,
) -> bool:
    if force_sonarqube_cloud or org is not None or _is_sonarqube_cloud_url(url):
        return True
    return url is None and is_http_enabled


def _resolve_url(is_sonarqube_cloud: bool, url: str | None) -> str:
    if is_sonarqube_cloud:
        return url if url is not None else SONARCLOUD_IO_URL
    # For SonarQube Server the URL must be set (validated earlier)
    return url or ""


def _resolve_workspace_path() -> Path | None:
    override = os.environ.get(MCP_WORKSPACE_PATH_OVERRIDE_PROPERTY)
    path_str = override if (override and override.strip()) else MCP_WORKSPACE_PATH
    candidate = Path(path_str).resolve()
    return candidate if candidate.is_dir() else None

