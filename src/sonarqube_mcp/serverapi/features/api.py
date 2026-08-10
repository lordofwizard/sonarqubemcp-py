# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""FeaturesApi — async REST client for /api/features/*.

Ported from:
  serverapi/features/FeaturesApi.java
"""
from __future__ import annotations

import json

from sonarqube_mcp.serverapi.features.enums import Feature
from sonarqube_mcp.serverapi.helper import ServerApiHelper


class FeaturesApi:
    FEATURES_LIST_PATH = "/api/features/list"

    def __init__(self, helper: ServerApiHelper) -> None:
        self._helper = helper

    async def list_features(self) -> set[Feature]:
        response = await self._helper.get(self.FEATURES_LIST_PATH)
        feature_keys: list[str] = json.loads(response.body_as_string())
        result: set[Feature] = set()
        for key in feature_keys:
            feature = Feature.from_key(key)
            if feature is not None:
                result.add(feature)
        return result
