# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""Response DTOs for the Rules REST API.

Ported from:
  serverapi/rules/response/SearchResponse.java
  serverapi/rules/response/ShowResponse.java
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

# ---------------------------------------------------------------------------
# SearchResponse DTOs
# ---------------------------------------------------------------------------


class RuleParameter(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    key: str | None = None
    value: str | None = None


class ActiveRule(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    params: list[RuleParameter] | None = None


class SearchResponse(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    total: int | None = None
    p: int | None = None
    ps: int | None = None
    actives: dict[str, list[ActiveRule]] | None = None


# ---------------------------------------------------------------------------
# ShowResponse DTOs
# ---------------------------------------------------------------------------


class Impact(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    software_quality: str | None = Field(None, alias="softwareQuality")
    severity: str | None = None


class Param(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    key: str | None = None
    html_desc: str | None = Field(None, alias="htmlDesc")
    default_value: str | None = Field(None, alias="defaultValue")
    type: str | None = None


class DescriptionSection(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    key: str | None = None
    content: str | None = None


class Rule(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    key: str | None = None
    repo: str | None = None
    name: str | None = None
    created_at: str | None = Field(None, alias="createdAt")
    html_desc: str | None = Field(None, alias="htmlDesc")
    md_desc: str | None = Field(None, alias="mdDesc")
    severity: str | None = None
    status: str | None = None
    is_template: bool | None = Field(None, alias="isTemplate")
    tags: list[str] | None = None
    sys_tags: list[str] | None = Field(None, alias="sysTags")
    lang: str | None = None
    lang_name: str | None = Field(None, alias="langName")
    params: list[Param] | None = None
    default_debt_rem_fn_type: str | None = Field(None, alias="defaultDebtRemFnType")
    default_debt_rem_fn_coeff: str | None = Field(None, alias="defaultDebtRemFnCoeff")
    default_debt_rem_fn_offset: str | None = Field(None, alias="defaultDebtRemFnOffset")
    effort_to_fix_description: str | None = Field(None, alias="effortToFixDescription")
    debt_overloaded: bool | None = Field(None, alias="debtOverloaded")
    debt_rem_fn_type: str | None = Field(None, alias="debtRemFnType")
    debt_rem_fn_coeff: str | None = Field(None, alias="debtRemFnCoeff")
    debt_rem_fn_offset: str | None = Field(None, alias="debtRemFnOffset")
    type: str | None = None
    default_rem_fn_type: str | None = Field(None, alias="defaultRemFnType")
    default_rem_fn_gap_multiplier: str | None = Field(None, alias="defaultRemFnGapMultiplier")
    default_rem_fn_base_effort: str | None = Field(None, alias="defaultRemFnBaseEffort")
    rem_fn_type: str | None = Field(None, alias="remFnType")
    rem_fn_gap_multiplier: str | None = Field(None, alias="remFnGapMultiplier")
    rem_fn_base_effort: str | None = Field(None, alias="remFnBaseEffort")
    rem_fn_overloaded: bool | None = Field(None, alias="remFnOverloaded")
    gap_description: str | None = Field(None, alias="gapDescription")
    scope: str | None = None
    is_external: bool | None = Field(None, alias="isExternal")
    description_sections: list[DescriptionSection] | None = Field(None, alias="descriptionSections")
    education_principles: list[str] | None = Field(None, alias="educationPrinciples")
    clean_code_attribute: str | None = Field(None, alias="cleanCodeAttribute")
    clean_code_attribute_category: str | None = Field(None, alias="cleanCodeAttributeCategory")
    impacts: list[Impact] | None = None


class ShowResponse(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    rule: Rule | None = None
    actives: list[str] | None = None
