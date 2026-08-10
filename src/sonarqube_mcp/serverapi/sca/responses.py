# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for the SCA (Software Composition Analysis) API.

Ported from:
  serverapi/sca/response/DependencyRisksResponse.java
  serverapi/sca/response/FeatureEnabledResponse.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class FeatureEnabledResponse(BaseModel):
    """Response DTO for the SCA feature-enabled endpoint."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    enabled: bool


class Assignee(BaseModel):
    """Assignee within an IssueRelease."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    login: str | None = None
    name: str | None = None
    avatar: str | None = None
    active: bool | None = None


class Release(BaseModel):
    """Release record within an IssueRelease."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    key: str | None = None
    branch_uuid: str | None = Field(None, alias="branchUuid")
    package_url: str | None = Field(None, alias="packageUrl")
    package_manager: str | None = Field(None, alias="packageManager")
    package_name: str | None = Field(None, alias="packageName")
    version: str | None = None
    license_expression: str | None = Field(None, alias="licenseExpression")
    known: bool | None = None
    known_package: bool | None = Field(None, alias="knownPackage")
    newly_introduced: bool | None = Field(None, alias="newlyIntroduced")
    direct_summary: bool | None = Field(None, alias="directSummary")
    scope_summary: str | None = Field(None, alias="scopeSummary")
    production_scope_summary: bool | None = Field(None, alias="productionScopeSummary")
    dependency_file_paths: list[str] | None = Field(None, alias="dependencyFilePaths")


class IssueRelease(BaseModel):
    """A single dependency risk issue-release entry."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    key: str | None = None
    severity: str | None = None
    original_severity: str | None = Field(None, alias="originalSeverity")
    manual_severity: str | None = Field(None, alias="manualSeverity")
    show_increased_severity_warning: bool | None = Field(None, alias="showIncreasedSeverityWarning")
    release: Release | None = None
    type: str | None = None
    quality: str | None = None
    status: str | None = None
    created_at: str | None = Field(None, alias="createdAt")
    assignee: Assignee | None = None
    comment_count: int | None = Field(None, alias="commentCount")
    vulnerability_id: str | None = Field(None, alias="vulnerabilityId")
    cwe_ids: list[str] | None = Field(None, alias="cweIds")
    cvss_score: str | None = Field(None, alias="cvssScore")
    withdrawn: bool | None = None
    spdx_license_id: str | None = Field(None, alias="spdxLicenseId")
    transitions: list[str] | None = None
    actions: list[str] | None = None


class Branch(BaseModel):
    """Branch entry within a DependencyRisksResponse."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    uuid: str | None = None
    key: str | None = None
    is_pull_request: bool | None = Field(None, alias="isPullRequest")
    project_key: str | None = Field(None, alias="projectKey")
    project_name: str | None = Field(None, alias="projectName")


class Page(BaseModel):
    """Pagination metadata."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    page_index: int | None = Field(None, alias="pageIndex")
    page_size: int | None = Field(None, alias="pageSize")
    total: int | None = None


class DependencyRisksResponse(BaseModel):
    """Top-level response DTO for GET /sca/issues-releases."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    issues_releases: list[IssueRelease] | None = Field(None, alias="issuesReleases")
    branches: list[Branch] | None = None
    count_without_filters: int | None = Field(None, alias="countWithoutFilters")
    page: Page | None = None
