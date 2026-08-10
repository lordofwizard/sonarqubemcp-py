# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""ShowRuleTool.

Ported from:
  tools/rules/ShowRuleTool.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.serverapi.rules.responses import Rule
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.rules.responses import (
    DescriptionSection,
    Impact,
    ShowRuleToolResponse,
)
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder

KEY_PROPERTY = "key"


class ShowRuleTool(Tool):
    """Show detailed information about a SonarQube rule."""

    TOOL_NAME: str = "show_rule"

    def __init__(self, server_api_provider: ServerApiProvider) -> None:
        definition = (
            SchemaToolBuilder.for_output(ShowRuleToolResponse)
            .set_name(self.TOOL_NAME)
            .set_title("Show SonarQube Rule Details")
            .set_description("Shows detailed information about a SonarQube rule.")
            .add_required_string_property(KEY_PROPERTY, "The rule key (e.g. javascript:EmptyBlock)")
            .set_read_only_hint()
            .build()
        )
        super().__init__(definition, ToolCategory.RULES)
        self._server_api_provider = server_api_provider

    async def execute(self, arguments: _Arguments) -> _Result:
        rule_key = arguments.get_string_or_throw(KEY_PROPERTY)
        server_api = await self._server_api_provider.get()
        response = await server_api.rules_api().show_rule(rule_key)
        rule = response.rule
        tool_response = _build_structured_content(rule)
        return _Result.success(tool_response)


def _build_structured_content(rule: Rule | None) -> ShowRuleToolResponse:
    if rule is None:
        return ShowRuleToolResponse.model_validate({})

    impacts: list[Impact] = []
    if rule.impacts:
        impacts = [
            Impact(softwareQuality=i.software_quality, severity=i.severity)
            for i in rule.impacts
        ]

    sections: list[DescriptionSection] = []
    if rule.description_sections:
        sections = [DescriptionSection(content=s.content) for s in rule.description_sections]

    return ShowRuleToolResponse(
        key=rule.key,
        name=rule.name,
        severity=rule.severity,
        type=rule.type,
        lang=rule.lang,
        langName=rule.lang_name,
        htmlDesc=rule.html_desc,
        impacts=impacts if impacts else None,
        descriptionSections=sections if sections else None,
    )
