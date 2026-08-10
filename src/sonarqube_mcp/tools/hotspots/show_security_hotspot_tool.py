# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""ShowSecurityHotspotTool.

Ported from:
  tools/hotspots/ShowSecurityHotspotTool.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.hotspots.responses import ShowResponse
from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.hotspots.responses import (
    ShowComment,
    ShowFlow,
    ShowLocation,
    ShowRule,
    ShowSecurityHotspotToolResponse,
    ShowTextRange,
)
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder

HOTSPOT_KEY_PROPERTY = "hotspotKey"


class ShowSecurityHotspotTool(Tool):
    """Get detailed information about a specific Security Hotspot."""

    TOOL_NAME: str = "show_security_hotspot"

    def __init__(self, server_api_provider: ServerApiProvider) -> None:
        definition = (
            SchemaToolBuilder.for_output(ShowSecurityHotspotToolResponse)
            .set_name(self.TOOL_NAME)
            .set_title("Show SonarQube Security Hotspot Details")
            .set_description(
                "Get detailed information about a specific Security Hotspot, including rule details, "
                "code context, flows, and comments."
            )
            .add_required_string_property(HOTSPOT_KEY_PROPERTY, "The key of the Security Hotspot to retrieve")
            .set_read_only_hint()
            .build()
        )
        super().__init__(definition, ToolCategory.SECURITY_HOTSPOTS)
        self._server_api_provider = server_api_provider

    async def execute(self, arguments: _Arguments) -> _Result:
        hotspot_key = arguments.get_string_or_throw(HOTSPOT_KEY_PROPERTY)
        server_api = await self._server_api_provider.get()
        response = await server_api.hotspots_api().show(hotspot_key)
        tool_response = _build_structured_content(response)
        return _Result.success(tool_response)


def _build_structured_content(response: ShowResponse) -> ShowSecurityHotspotToolResponse:
    text_range: ShowTextRange | None = None
    if response.text_range is not None:
        text_range = ShowTextRange(
            startLine=response.text_range.start_line,
            endLine=response.text_range.end_line,
            startOffset=response.text_range.start_offset,
            endOffset=response.text_range.end_offset,
        )

    flows: list[ShowFlow] = []
    if response.flows is not None:
        for flow in response.flows:
            locations = []
            if flow.locations is not None:
                for loc in flow.locations:
                    loc_tr: ShowTextRange | None = None
                    if loc.text_range is not None:
                        loc_tr = ShowTextRange(
                            startLine=loc.text_range.start_line,
                            endLine=loc.text_range.end_line,
                            startOffset=loc.text_range.start_offset,
                            endOffset=loc.text_range.end_offset,
                        )
                    locations.append(
                        ShowLocation(component=loc.component, textRange=loc_tr, msg=loc.msg)
                    )
            flows.append(ShowFlow(locations=locations))

    comments: list[ShowComment] = []
    if response.comments is not None:
        for c in response.comments:
            comments.append(
                ShowComment(
                    key=c.key,
                    login=c.login,
                    htmlText=c.html_text,
                    markdown=c.markdown,
                    updatable=c.updatable or False,
                    createdAt=c.created_at,
                )
            )

    rule_obj = response.rule
    rule: ShowRule | None = None
    if rule_obj is not None:
        rule = ShowRule(
            key=rule_obj.key,
            name=rule_obj.name,
            securityCategory=rule_obj.security_category,
            vulnerabilityProbability=rule_obj.vulnerability_probability,
            riskDescription=rule_obj.risk_description,
            vulnerabilityDescription=rule_obj.vulnerability_description,
            fixRecommendations=rule_obj.fix_recommendations,
        )

    security_category = response.security_category
    if security_category is None and rule_obj is not None:
        security_category = rule_obj.security_category

    vuln_probability = response.vulnerability_probability
    if vuln_probability is None and rule_obj is not None:
        vuln_probability = rule_obj.vulnerability_probability

    component_key = response.component.key if response.component is not None else None
    project_key = response.project.key if response.project is not None else None

    return ShowSecurityHotspotToolResponse(
        key=response.key,
        component=component_key,
        project=project_key,
        securityCategory=security_category,
        vulnerabilityProbability=vuln_probability,
        status=response.status,
        resolution=response.resolution,
        line=response.line,
        message=response.message,
        assignee=response.assignee,
        author=response.author,
        creationDate=response.creation_date,
        updateDate=response.update_date,
        textRange=text_range,
        flows=flows,
        comments=comments,
        rule=rule,
        canChangeStatus=response.can_change_status or False,
    )
