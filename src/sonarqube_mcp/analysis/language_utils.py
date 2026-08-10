# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Language utilities for SonarQube plugin/language mapping.

The original Java class depends on ``SonarLanguage`` from sonarlint-core and
the ``Language`` enum from the SonarLint RPC protocol.  Since those Java
libraries have no Python bindings, languages are represented here as plain
``str`` constants matching the SonarLanguage / Language enum names exactly.

``get_valid_language_names()`` and ``get_sonar_language_from_input()`` work
with the same string keys so callers in Phase D tools can use them without
the SL Core dependency.
"""
from __future__ import annotations

# --------------------------------------------------------------------------- #
# Plugin-key → supported language names mapping                               #
# --------------------------------------------------------------------------- #
# Each value is a frozenset of language-name strings (matching Java Language enum).
# Empty frozenset = plugin present but contributes no analysable language to us
# (e.g. ``javasymbolicexecution`` is a pure helper plugin).
SUPPORTED_LANGUAGES_BY_PLUGIN_KEY: dict[str, frozenset[str]] = {
    "kotlin": frozenset({"KOTLIN"}),
    "java": frozenset({"JAVA"}),
    "iac": frozenset({"CLOUDFORMATION", "KUBERNETES", "TERRAFORM", "AZURERESOURCEMANAGER", "ANSIBLE", "DOCKER"}),
    "python": frozenset({"PYTHON", "IPYTHON"}),
    "ruby": frozenset({"RUBY"}),
    "javasymbolicexecution": frozenset(),
    "go": frozenset({"GO"}),
    "javascript": frozenset({"JS", "TS", "JSP"}),
    "text": frozenset({"SECRETS"}),
    "textenterprise": frozenset({"SECRETS"}),
    "php": frozenset({"PHP"}),
    "xml": frozenset({"XML"}),
    "web": frozenset({"HTML", "CSS"}),
}

# --------------------------------------------------------------------------- #
# Extension → language name (unambiguous only)                                #
# --------------------------------------------------------------------------- #
# Maps file extension (without leading dot, lower-case) to a single language.
# Extensions shared by multiple languages are excluded so resolution is unambiguous.
# This is a static approximation of the Java ``buildUnambiguousSuffixKeyIndex()``
# which pulled data from ``SonarLanguage.getDefaultFileSuffixes()``.
_EXTENSION_TO_LANGUAGE: dict[str, str] = {
    "kt": "KOTLIN",
    "kts": "KOTLIN",
    "java": "JAVA",
    "tf": "TERRAFORM",
    "tfvars": "TERRAFORM",
    "bicep": "AZURERESOURCEMANAGER",
    "py": "PYTHON",
    "ipynb": "IPYTHON",
    "rb": "RUBY",
    "go": "GO",
    "js": "JS",
    "mjs": "JS",
    "cjs": "JS",
    "jsx": "JS",
    "ts": "TS",
    "tsx": "TS",
    "mts": "TS",
    "cts": "TS",
    "jsp": "JSP",
    "php": "PHP",
    "php3": "PHP",
    "php4": "PHP",
    "php5": "PHP",
    "php7": "PHP",
    "phtml": "PHP",
    "xml": "XML",
    "html": "HTML",
    "htm": "HTML",
    "xhtml": "HTML",
    "css": "CSS",
    "vue": "JS",
    "dockerfile": "DOCKER",
    "yaml": "CLOUDFORMATION",
    "yml": "ANSIBLE",
}

# Primary file extension to use when writing a temp file for analysis.
_LANGUAGE_PRIMARY_EXTENSION: dict[str, str] = {
    "KOTLIN": ".kt",
    "JAVA": ".java",
    "CLOUDFORMATION": ".yaml",
    "KUBERNETES": ".yaml",
    "TERRAFORM": ".tf",
    "AZURERESOURCEMANAGER": ".bicep",
    "ANSIBLE": ".yml",
    "DOCKER": "dockerfile",
    "PYTHON": ".py",
    "IPYTHON": ".ipynb",
    "RUBY": ".rb",
    "GO": ".go",
    "JS": ".js",
    "TS": ".ts",
    "JSP": ".jsp",
    "SECRETS": ".txt",
    "PHP": ".php",
    "XML": ".xml",
    "HTML": ".html",
    "CSS": ".css",
}


def get_supported_language_names() -> set[str]:
    """Return the set of all supported language-name strings."""
    result: set[str] = set()
    for langs in SUPPORTED_LANGUAGES_BY_PLUGIN_KEY.values():
        result |= langs
    return result


def get_valid_language_names() -> list[str]:
    """Return sorted list of valid language identifiers (names + extensions)."""
    names = {lang.lower() for lang in get_supported_language_names()}
    names |= set(_EXTENSION_TO_LANGUAGE.keys())
    return sorted(names)


def get_sonar_language_from_input(language_input: str | None) -> str | None:
    """Resolve a user-supplied language string to a canonical language-name string.

    Matching priority (same as Java):
    1. Exact match (case-insensitive) against supported language names.
    2. Extension-key lookup (leading dot stripped, lower-cased).
    Returns ``None`` when *language_input* is ``None`` or unrecognised.
    """
    if language_input is None:
        return None
    normalised = language_input.lower()
    for lang in get_supported_language_names():
        if lang.lower() == normalised:
            return lang
    # Try as file extension
    ext_key = normalised.lstrip(".")
    return _EXTENSION_TO_LANGUAGE.get(ext_key)


def resolve_analysis_file_extension(language_input: str | None, language: str) -> str:
    """Return the file extension (with leading dot) to use for a temp analysis file.

    Mirrors ``LanguageUtils.resolveAnalysisFileExtension``.
    """
    if language_input is not None:
        ext_key = language_input.lower().lstrip(".")
        # If the input IS an extension that matches this language, use it directly
        resolved_lang = _EXTENSION_TO_LANGUAGE.get(ext_key)
        if resolved_lang == language:
            ext = f".{ext_key}"
            return _normalise_extension(ext)

    primary = _LANGUAGE_PRIMARY_EXTENSION.get(language, ".txt")
    return _normalise_extension(primary)


def _normalise_extension(ext: str) -> str:
    if not ext or ext.isspace():
        return ".txt"
    return ext if ext.startswith(".") else f".{ext}"
