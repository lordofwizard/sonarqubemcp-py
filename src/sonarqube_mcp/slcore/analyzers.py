# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""AnalyzersAndLanguagesEnabled — data class for plugin/language sync results.

Ported from the nested record ``BackendService.AnalyzersAndLanguagesEnabled``
in ``slcore/BackendService.java``.

Only the data class is ported here; ``BackendService`` itself is Phase E's stub.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AnalyzersAndLanguagesEnabled:
    """Immutable record of downloaded analyzer JARs and the languages they cover.

    Fields
    ------
    plugin_paths:
        Absolute paths to the downloaded analyzer JAR files.
        Corresponds to Java ``Set<Path> pluginsPaths``.
    enabled_languages:
        Set of language string keys (e.g. ``"java"``, ``"py"``) supported by
        the downloaded analyzers.  We use ``frozenset[str]`` instead of a Java
        ``EnumSet<Language>`` because the Python port has no SonarLint Language
        enum — language constants live in ``analysis/language_utils.py``.
    """

    plugin_paths: frozenset[Path]
    enabled_languages: frozenset[str]
