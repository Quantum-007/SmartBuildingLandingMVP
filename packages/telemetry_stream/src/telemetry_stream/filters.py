"""Query-string helpers for topic filters."""

from __future__ import annotations

from typing import Any

from telemetry_stream.bus import TopicFilter
from telemetry_stream.schemas import AlertSeverity, FrameType


def parse_topic_filter(params: Any) -> TopicFilter:
    def _get(name: str) -> str | None:
        value = params.get(name)
        if value is None:
            return None
        text = str(value).strip()
        return text or None

    building_id = _get("building_id") or _get("building")
    neighborhood_block = _get("neighborhood_block") or _get("block")
    severity_raw = _get("severity")
    min_severity_raw = _get("min_severity")
    frame_type_raw = _get("frame_type")

    severity = AlertSeverity(severity_raw) if severity_raw else None
    min_severity = AlertSeverity(min_severity_raw) if min_severity_raw else None
    frame_type = FrameType(frame_type_raw) if frame_type_raw else None
    return TopicFilter(
        building_id=building_id,
        neighborhood_block=neighborhood_block,
        severity=severity,
        min_severity=min_severity,
        frame_type=frame_type,
    )


def parse_since(params: Any, last_event_id: str | None = None) -> int:
    raw = None
    if hasattr(params, "get"):
        raw = params.get("since")
    if raw is None and last_event_id:
        raw = last_event_id
    if raw is None or raw == "":
        return 0
    return max(0, int(raw))
