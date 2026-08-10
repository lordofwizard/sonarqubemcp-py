# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""ChangeSecurityHotspotStatusTool.

Ported from:
  tools/hotspots/ChangeSecurityHotspotStatusTool.java
"""
from __future__ import annotations

from sonarqube_mcp.serverapi.provider import ServerApiProvider
from sonarqube_mcp.tools.base import Tool, ToolCategory, _Arguments, _Result
from sonarqube_mcp.tools.hotspots.responses import ChangeSecurityHotspotStatusToolResponse
from sonarqube_mcp.tools.schema_builder import SchemaToolBuilder

_VALID_STATUSES = ["TO_REVIEW", "REVIEWED"]
_VALID_RESOLUTIONS = ["FIXED", "SAFE", "ACKNOWLEDGED"]

HOTSPOT_KEY_PROPERTY = "hotspotKey"
STATUS_PROPERTY = "status"
RESOLUTION_PROPERTY = "resolution"
COMMENT_PROPERTY = "comment"


class ChangeSecurityHotspotStatusTool(Tool):
    """Change the status of a Security Hotspot to review it."""

    TOOL_NAME: str = "change_security_hotspot_status"

    def __init__(self, server_api_provider: ServerApiProvider) -> None:
        definition = (
            SchemaToolBuilder.for_output(ChangeSecurityHotspotStatusToolResponse)
            .set_name(self.TOOL_NAME)
            .set_title("Change SonarQube Security Hotspot Status")
            .set_description(
                "Change the status of a Security Hotspot to review it. "
                "When marking as REVIEWED, you must specify a resolution.\n"
                "- TO_REVIEW: Mark the Security Hotspot as needing review\n"
                "- REVIEWED: Mark the Security Hotspot as reviewed with one of these resolutions:\n"
                "  * FIXED: A fix has been implemented\n"
                "  * SAFE: Reviewed and determined to be safe\n"
                "  * ACKNOWLEDGED: Acknowledged as a risk but accepted\n"
                "You can optionally add a comment to explain your review decision."
            )
            .add_required_string_property(HOTSPOT_KEY_PROPERTY, "The key of the Security Hotspot to update")
            .add_required_enum_property(STATUS_PROPERTY, _VALID_STATUSES, "The new status of the Security Hotspot")
            .add_enum_property(
                RESOLUTION_PROPERTY,
                _VALID_RESOLUTIONS,
                "The resolution when status is REVIEWED. Required if status is REVIEWED",
            )
            .add_string_property(COMMENT_PROPERTY, "An optional comment explaining the review decision")
            .build()
        )
        super().__init__(definition, ToolCategory.SECURITY_HOTSPOTS)
        self._server_api_provider = server_api_provider

    async def execute(self, arguments: _Arguments) -> _Result:
        hotspot_key = arguments.get_string_or_throw(HOTSPOT_KEY_PROPERTY)
        status = arguments.get_enum_or_throw(STATUS_PROPERTY, _VALID_STATUSES)
        comment = arguments.get_optional_string(COMMENT_PROPERTY)
        resolution = arguments.get_optional_enum_value(RESOLUTION_PROPERTY, _VALID_RESOLUTIONS)

        if status == "REVIEWED" and (resolution is None or resolution == ""):
            return _Result.failure(
                "Resolution is required when status is REVIEWED. Valid resolutions: "
                + ", ".join(_VALID_RESOLUTIONS)
            )

        if status == "TO_REVIEW" and resolution is not None and resolution != "":
            return _Result.failure("Resolution should not be provided when status is TO_REVIEW")

        server_api = await self._server_api_provider.get()
        await server_api.hotspots_api().change_status(hotspot_key, status, resolution, comment)

        message = "The Security Hotspot status was successfully changed."
        response = ChangeSecurityHotspotStatusToolResponse(
            success=True,
            message=message,
            hotspotKey=hotspot_key,
            newStatus=status,
            newResolution=resolution,
        )
        return _Result.success(response)
