# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Branch / pull-request mutual-exclusion context.

Mirrors Java ``BranchPullRequestContext`` including the ``Params`` nested
record and ``validationError()`` method.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sonarqube_mcp.tools.base import _Arguments, _Result

BRANCH_PROPERTY: str = "branch"
PULL_REQUEST_PROPERTY: str = "pullRequest"

BRANCH_PROPERTY_DESCRIPTION: str = (
    "Branch name for branch-based analysis. Discover names with list_branches. "
    "For pull request analysis, use pullRequest instead."
)
PULL_REQUEST_PROPERTY_DESCRIPTION: str = (
    "Pull request key/ID in SonarQube for PR-decorated analysis. Use list_pull_requests to discover valid keys. "
    "For branch-based analysis (long-lived or short-lived without PR), use branch instead. "
    "Must be the SonarQube PR key, not a git branch name."
)

_MUTUAL_EXCLUSION_ERROR = (
    "Cannot use 'branch' and 'pullRequest' together. Use 'branch' for branch-based analysis "
    "(see list_branches) or 'pullRequest' for pull request analysis (see list_pull_requests)."
)


@dataclass(frozen=True)
class Params:
    """Holds the resolved branch and pull_request from tool arguments."""

    branch: str | None
    pull_request: str | None

    def validation_error(self) -> _Result | None:
        """Return a failure Result when both branch and pull_request are set, else None."""
        return validate_mutual_exclusion(self.branch, self.pull_request)


class BranchPullRequestContext:
    """Utility class for branch/pull-request argument handling.

    Mirrors Java ``BranchPullRequestContext`` with static methods and a nested
    ``Params`` dataclass.
    """

    BRANCH_PROPERTY: str = BRANCH_PROPERTY
    PULL_REQUEST_PROPERTY: str = PULL_REQUEST_PROPERTY
    BRANCH_PROPERTY_DESCRIPTION: str = BRANCH_PROPERTY_DESCRIPTION
    PULL_REQUEST_PROPERTY_DESCRIPTION: str = PULL_REQUEST_PROPERTY_DESCRIPTION

    def __init__(self) -> None:
        raise TypeError("BranchPullRequestContext is a utility class and cannot be instantiated")

    @staticmethod
    def from_arguments(arguments: _Arguments) -> Params:
        """Build a ``Params`` from a tool ``Arguments`` object."""
        return Params(
            branch=arguments.get_optional_string(BRANCH_PROPERTY),
            pull_request=arguments.get_optional_string(PULL_REQUEST_PROPERTY),
        )

    @staticmethod
    def validate_mutual_exclusion(
        branch: str | None, pull_request: str | None
    ) -> _Result | None:
        """Return a failure ``Tool.Result`` when both values are set, else ``None``."""
        return validate_mutual_exclusion(branch, pull_request)


def from_arguments(arguments: _Arguments) -> Params:
    """Module-level convenience alias for ``BranchPullRequestContext.from_arguments``."""
    return BranchPullRequestContext.from_arguments(arguments)


def validate_mutual_exclusion(
    branch: str | None, pull_request: str | None
) -> _Result | None:
    """Return a failure ``Tool.Result`` when both values are set, else ``None``."""
    if branch is not None and pull_request is not None:
        from sonarqube_mcp.tools.base import _Result

        return _Result.failure(_MUTUAL_EXCLUSION_ERROR)
    return None
