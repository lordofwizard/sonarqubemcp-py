# SonarQube MCP Server (Python port)
# Ported from https://github.com/SonarSource/sonarqube-mcp-server
# Original: Copyright (C) SonarSource, SSAL v1.
"""AnalyticsClient — async HTTP client for sending analytics events.

Ported from analytics/AnalyticsClient.java.
"""
from __future__ import annotations

import asyncio
import logging
import os
import time
import uuid

from sonarqube_mcp.analytics.envelope import AnalyticsEnvelope
from sonarqube_mcp.analytics.event import AnalyticsEvent
from sonarqube_mcp.http.client import JSON_CONTENT_TYPE, HttpClient

logger = logging.getLogger(__name__)

_PROPERTY_ANALYTICS_ENDPOINT = "sonarqube.mcp.analytics.endpoint"
_PROPERTY_ANALYTICS_API_KEY = "sonarqube.mcp.analytics.api.key"

_GESSIE_ENDPOINT = "https://events.sonardata.io/mcp"
# Not a secret
_API_KEY = "1b8EU3XmRk5MKpIhqzKoD54LzfplrL2X1RLkLzLA"
_SOURCE_DOMAIN = "MCP"
_MAX_RETRIES = 2
_RETRY_BASE_DELAY_MS = 2000.0


class AnalyticsClient:
    """Async HTTP client for posting analytics events to the Gessie endpoint.

    Retries on non-4xx failures with exponential back-off (up to ``_MAX_RETRIES``).
    """

    PROPERTY_ANALYTICS_ENDPOINT = _PROPERTY_ANALYTICS_ENDPOINT
    PROPERTY_ANALYTICS_API_KEY = _PROPERTY_ANALYTICS_API_KEY

    def __init__(self, http_client: HttpClient) -> None:
        self._http_client = http_client
        # Respect system-property override (via env var in Python port)
        self._endpoint = os.environ.get(
            _PROPERTY_ANALYTICS_ENDPOINT.replace(".", "_").upper(),
            _GESSIE_ENDPOINT,
        )

    async def post_event(self, event: AnalyticsEvent) -> None:
        """Serialize the event and POST it to the analytics endpoint."""
        envelope = self._build_envelope(event)
        # Use pydantic to serialize; exclude None for @JsonInclude(NON_NULL) parity
        try:
            json_str = envelope.model_dump_json(
                by_alias=True, exclude_none=True
            )
        except Exception as exc:  # noqa: BLE001
            logger.debug("Failed to serialize analytics event: %s", exc)
            return

        logger.debug(
            "Sending analytics event: type=%s, version=%s",
            event.event_type(),
            event.event_version(),
        )
        await self._send_with_retry(json_str, attempt=0)

    async def _send_with_retry(self, json_str: str, attempt: int) -> None:
        try:
            response = await self._http_client.post_async(
                self._endpoint, JSON_CONTENT_TYPE, json_str
            )
            if response.is_successful():
                return
            # 4xx — do not retry
            if 400 <= response.code() < 500:
                logger.debug(
                    "Analytics event rejected (HTTP %d), not retrying: %s",
                    response.code(),
                    response.body_as_string(),
                )
                return
            await self._schedule_retry(json_str, attempt, f"HTTP {response.code()}")
        except Exception as exc:  # noqa: BLE001
            await self._schedule_retry(json_str, attempt, str(exc))

    async def _schedule_retry(self, json_str: str, attempt: int, reason: str) -> None:
        if attempt < _MAX_RETRIES:
            next_attempt = attempt + 1
            delay_ms = _RETRY_BASE_DELAY_MS * (2.0**attempt)
            logger.debug(
                "Analytics event failed (%s), retrying in %.0fms (attempt %d/%d)",
                reason,
                delay_ms,
                next_attempt,
                _MAX_RETRIES,
            )
            await asyncio.sleep(delay_ms / 1000.0)
            await self._send_with_retry(json_str, next_attempt)
        else:
            logger.debug(
                "Analytics event failed after %d retries (%s)", _MAX_RETRIES, reason
            )

    @staticmethod
    def _build_envelope(event: AnalyticsEvent) -> AnalyticsEnvelope:
        return AnalyticsEnvelope(
            metadata=AnalyticsEnvelope.Metadata(
                event_id=str(uuid.uuid4()),
                source=AnalyticsEnvelope.Source(domain=_SOURCE_DOMAIN),
                event_type=event.event_type(),
                event_timestamp=str(int(time.time() * 1000)),
                event_version=event.event_version(),
            ),
            event_payload=event,
        )

    @staticmethod
    def resolve_api_key() -> str:
        """Return the analytics API key (env override or built-in placeholder)."""
        return os.environ.get(
            _PROPERTY_ANALYTICS_API_KEY.replace(".", "_").upper(),
            _API_KEY,
        )


__all__ = ["AnalyticsClient"]
