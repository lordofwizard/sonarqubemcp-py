# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Entry point for the sonarqube_mcp package.

Mirrors the Java ``SonarQubeMcpServer.main(String[] args)``:
- No CLI args required; all configuration is via environment variables.
- Instantiates ``SonarQubeMcpServer`` and calls ``start()``.
- Configures structured logging before server construction.
- Handles graceful shutdown on exit.
"""
from __future__ import annotations

import asyncio
import os
import sys


def main() -> None:
    """CLI entry point bound by pyproject.toml [project.scripts].

    Reads environment, configures logging, constructs the server, and
    runs the async event loop until the server exits.
    """
    env = dict(os.environ)

    # ---------------------------------------------------------------------- #
    # Configure logging early (before server construction)                    #
    # ---------------------------------------------------------------------- #
    from sonarqube_mcp.logging import configure_logging, is_debug_enabled

    # Build a minimal configuration object just for logging settings.
    # We need STORAGE_PATH and log-related flags.
    storage_path_str = env.get("STORAGE_PATH")
    log_to_file_disabled = (env.get("SONARQUBE_LOG_TO_FILE_DISABLED") or "false").lower() == "true"
    debug = is_debug_enabled()

    if storage_path_str is not None and not log_to_file_disabled:
        from pathlib import Path
        log_file = Path(storage_path_str) / "logs" / "mcp.log"
    else:
        log_file = None

    configure_logging(log_file=log_file, disabled=False, debug=debug)

    # ---------------------------------------------------------------------- #
    # Construct server                                                         #
    # ---------------------------------------------------------------------- #
    from sonarqube_mcp.server import SonarQubeMcpServer

    server = SonarQubeMcpServer(env)

    # ---------------------------------------------------------------------- #
    # Run async event loop                                                     #
    # ---------------------------------------------------------------------- #
    try:
        asyncio.run(_amain(server))
    except KeyboardInterrupt:
        pass
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001
        print(f"Fatal error: {exc}", file=sys.stderr)
        sys.exit(1)


async def _amain(server: object) -> None:
    """Async main: start the server and wait for it to stop."""
    from sonarqube_mcp.server import SonarQubeMcpServer

    assert isinstance(server, SonarQubeMcpServer)

    try:
        await server.start()
    finally:
        await server.shutdown()


if __name__ == "__main__":
    main()
