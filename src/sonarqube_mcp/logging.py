# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
from __future__ import annotations

import logging
import os
import sys
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path

import structlog

_SONARQUBE_DEBUG_ENABLED = "SONARQUBE_DEBUG_ENABLED"


def is_debug_enabled() -> bool:
    """Return True when SONARQUBE_DEBUG_ENABLED is set to 'true' (case-insensitive)."""
    env_value = os.environ.get(_SONARQUBE_DEBUG_ENABLED)
    if env_value is not None:
        return env_value.lower() == "true"
    return False


def configure_logging(
    log_file: Path | None = None,
    disabled: bool = False,
    debug: bool = False,
) -> None:
    """Configure structlog + stdlib logging.

    When *log_file* is given a TimedRotatingFileHandler (daily rotation) is
    added in addition to stderr output.  Setting *disabled* suppresses all
    handlers (useful for tests).
    """
    level = logging.DEBUG if (debug or is_debug_enabled()) else logging.INFO

    handlers: list[logging.Handler] = []

    if not disabled:
        stderr_handler = logging.StreamHandler(sys.stderr)
        stderr_handler.setLevel(level)
        handlers.append(stderr_handler)

        if log_file is not None:
            log_file.parent.mkdir(parents=True, exist_ok=True)
            file_handler = TimedRotatingFileHandler(
                str(log_file),
                when="midnight",
                interval=1,
                backupCount=30,
                encoding="utf-8",
            )
            file_handler.setLevel(level)
            handlers.append(file_handler)

    logging.basicConfig(
        level=level,
        handlers=handlers,
        force=True,
    )

    shared_processors: list[structlog.types.Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
    ]

    structlog.configure(
        processors=[
            *shared_processors,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        wrapper_class=structlog.make_filtering_bound_logger(level),
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """Return a bound structlog logger for *name*."""
    return structlog.get_logger(name)  # type: ignore[no-any-return]


class McpLogger:
    """Singleton wrapper retained for callers that do ``McpLogger.get_instance()``.

    Delegates to a module-level structlog logger; mirrors the Java API surface.
    Log lines are also echoed to stderr in the format ``LEVEL SonarQube MCP Server - …``
    to support MCP clients that read diagnostic output from stderr.
    """

    _instance: McpLogger | None = None
    _log: structlog.stdlib.BoundLogger = get_logger("sonarqube_mcp")

    @classmethod
    def get_instance(cls) -> McpLogger:
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @staticmethod
    def is_debug_enabled() -> bool:
        return is_debug_enabled()

    # ------------------------------------------------------------------ #
    # Logging helpers                                                      #
    # ------------------------------------------------------------------ #

    def info(self, message: str) -> None:
        self._log.info(message)
        _log_to_stderr("INFO", message)

    def debug(self, message: str, *args: object) -> None:
        if is_debug_enabled():
            formatted = message % args if args else message
            self._log.debug(formatted)
            _log_to_stderr("DEBUG", formatted)

    def warn(self, message: str) -> None:
        self._log.warning(message)
        _log_to_stderr("WARN", message)

    def error(self, message: str, exc: BaseException | None = None) -> None:
        if exc is not None:
            self._log.error(message, exc_info=exc)
            _log_to_stderr("ERROR", message)
            import traceback

            traceback.print_exc(file=sys.stderr)
        else:
            self._log.error(message)
            _log_to_stderr("ERROR", message)


def _log_to_stderr(level: str, message: str) -> None:
    print(f"{level} SonarQube MCP Server - {message}", file=sys.stderr, flush=True)
