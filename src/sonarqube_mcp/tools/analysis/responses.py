# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for the analysis tools.

Ported from:
  tools/analysis/AnalyzeCodeSnippetToolResponse.java
  tools/analysis/AnalyzeFileListToolResponse.java
  tools/analysis/ToggleAutomaticAnalysisToolResponse.java
  tools/analysis/RunAdvancedCodeAnalysisToolResponse.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

_MODEL_CONFIG = ConfigDict(extra="ignore", populate_by_name=True, frozen=True)


# ---------------------------------------------------------------------------
# AnalyzeCodeSnippetToolResponse
# ---------------------------------------------------------------------------


class AnalyzeCodeSnippetTextRange(BaseModel):
    """Location of an issue as a line range."""

    model_config = _MODEL_CONFIG

    start_line: int = Field(alias="startLine", description="Starting line number")
    end_line: int = Field(alias="endLine", description="Ending line number")


class AnalyzeCodeSnippetIssue(BaseModel):
    """A single issue found by local analysis."""

    model_config = _MODEL_CONFIG

    rule_key: str = Field(alias="ruleKey", description="Rule key that triggered the issue")
    primary_message: str = Field(
        alias="primaryMessage", description="Primary issue message"
    )
    severity: str = Field(description="Issue severity level")
    clean_code_attribute: str = Field(
        alias="cleanCodeAttribute", description="Clean code attribute"
    )
    impacts: str = Field(description="Software quality impacts")
    has_quick_fixes: bool = Field(
        alias="hasQuickFixes", description="Whether quick fixes are available"
    )
    text_range: AnalyzeCodeSnippetTextRange | None = Field(
        None, alias="textRange", description="Location in the code"
    )


class AnalyzeCodeSnippetToolResponse(BaseModel):
    """Top-level response for analyze_code_snippet."""

    model_config = _MODEL_CONFIG

    issues: list[AnalyzeCodeSnippetIssue] = Field(
        description="List of issues found in the code snippet"
    )
    issue_count: int = Field(alias="issueCount", description="Total number of issues")


# ---------------------------------------------------------------------------
# AnalyzeFileListToolResponse
# ---------------------------------------------------------------------------


class AnalyzeFileListTextRange(BaseModel):
    """Location of a finding as a line range."""

    model_config = _MODEL_CONFIG

    start_line: int = Field(alias="startLine", description="Starting line number")
    end_line: int = Field(alias="endLine", description="Ending line number")


class AnalyzeFileListFinding(BaseModel):
    """A single finding from SonarQube for IDE analysis."""

    model_config = _MODEL_CONFIG

    rule_key: str = Field(alias="ruleKey", description="Rule key that triggered the finding")
    severity: str | None = Field(None, description="Severity level of the finding")
    message: str = Field(description="Description of the finding")
    file_path: str | None = Field(
        None, alias="filePath", description="File path where the finding was detected"
    )
    text_range: AnalyzeFileListTextRange | None = Field(
        None, alias="textRange", description="Location in the source file"
    )


class AnalyzeFileListToolResponse(BaseModel):
    """Top-level response for analyze_file_list."""

    model_config = _MODEL_CONFIG

    findings: list[AnalyzeFileListFinding] = Field(
        description="List of findings from the analysis"
    )
    findings_count: int = Field(
        alias="findingsCount", description="Total number of findings"
    )


# ---------------------------------------------------------------------------
# ToggleAutomaticAnalysisToolResponse
# ---------------------------------------------------------------------------


class ToggleAutomaticAnalysisToolResponse(BaseModel):
    """Response for toggle_automatic_analysis."""

    model_config = _MODEL_CONFIG

    success: bool = Field(description="Whether the operation was successful")
    enabled: bool = Field(description="The new automatic analysis state")
    message: str = Field(description="Success or error message")


# ---------------------------------------------------------------------------
# RunAdvancedCodeAnalysisToolResponse
# ---------------------------------------------------------------------------


class RunAdvancedCodeAnalysisTextRange(BaseModel):
    """Line-range location of an issue."""

    model_config = _MODEL_CONFIG

    start_line: int = Field(alias="startLine", description="Starting line number (1-based)")
    end_line: int = Field(alias="endLine", description="Ending line number (1-based)")


class RunAdvancedCodeAnalysisLocation(BaseModel):
    """A secondary location within a flow."""

    model_config = _MODEL_CONFIG

    text_range: RunAdvancedCodeAnalysisTextRange | None = Field(
        None, alias="textRange", description="Text range of this location"
    )
    message: str | None = Field(None, description="Message explaining this location in the flow")
    file: str | None = Field(None, description="File path for this location")


class RunAdvancedCodeAnalysisFlow(BaseModel):
    """A data or control flow attached to an issue."""

    model_config = _MODEL_CONFIG

    type: str | None = Field(
        None, description="The type of flow: UNDEFINED, DATA, or EXECUTION"
    )
    description: str | None = Field(None, description="Description of the flow, if any")
    locations: list[RunAdvancedCodeAnalysisLocation] | None = Field(
        None, description="List of locations in this flow"
    )


class RunAdvancedCodeAnalysisIssue(BaseModel):
    """A single issue returned by A3S analysis."""

    model_config = _MODEL_CONFIG

    id: str = Field(description="Unique identifier of the issue")
    file_path: str | None = Field(
        None, alias="filePath", description="Project-relative path of the file containing the issue"
    )
    message: str = Field(description="Primary message of the issue")
    rule: str = Field(description="The rule key (e.g., java:S1854)")
    text_range: RunAdvancedCodeAnalysisTextRange | None = Field(
        None, alias="textRange", description="Location of the issue in the source file"
    )
    flows: list[RunAdvancedCodeAnalysisFlow] | None = Field(
        None, description="Secondary locations and flows for the issue"
    )


class RunAdvancedCodeAnalysisPatchResult(BaseModel):
    """Differential result comparing issues before/after a patch."""

    model_config = _MODEL_CONFIG

    new_issues: list[RunAdvancedCodeAnalysisIssue] = Field(
        default_factory=list,
        alias="newIssues",
        description="Issues that appear only in the patched version",
    )
    matched_issues: list[RunAdvancedCodeAnalysisIssue] = Field(
        default_factory=list,
        alias="matchedIssues",
        description="Issues that exist in both original and patched versions",
    )
    closed_issues: list[str] = Field(
        default_factory=list,
        alias="closedIssues",
        description="Issue IDs that were closed/fixed by the patch",
    )


class RunAdvancedCodeAnalysisError(BaseModel):
    """A non-fatal error returned by A3S analysis."""

    model_config = _MODEL_CONFIG

    code: str = Field(description="Error code identifying the type of failure")
    message: str = Field(description="Human-readable description of what went wrong")


class RunAdvancedCodeAnalysisToolResponse(BaseModel):
    """Top-level response for run_advanced_code_analysis."""

    model_config = _MODEL_CONFIG

    issues: list[RunAdvancedCodeAnalysisIssue] = Field(
        description="List of issues found in the analysis"
    )
    patch_result: RunAdvancedCodeAnalysisPatchResult | None = Field(
        None,
        alias="patchResult",
        description="Result of analyzing a patch, showing new, matched, and closed issues",
    )
    analysis_errors: list[RunAdvancedCodeAnalysisError] | None = Field(
        None,
        alias="analysisErrors",
        description="Non-fatal errors that occurred during analysis",
    )


__all__ = [
    "AnalyzeCodeSnippetIssue",
    "AnalyzeCodeSnippetTextRange",
    "AnalyzeCodeSnippetToolResponse",
    "AnalyzeFileListFinding",
    "AnalyzeFileListTextRange",
    "AnalyzeFileListToolResponse",
    "RunAdvancedCodeAnalysisError",
    "RunAdvancedCodeAnalysisFlow",
    "RunAdvancedCodeAnalysisIssue",
    "RunAdvancedCodeAnalysisLocation",
    "RunAdvancedCodeAnalysisPatchResult",
    "RunAdvancedCodeAnalysisTextRange",
    "RunAdvancedCodeAnalysisToolResponse",
    "ToggleAutomaticAnalysisToolResponse",
]
