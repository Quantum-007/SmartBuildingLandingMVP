"""Sensor drift, stuck-register, and spike detection."""

from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class AnomalyKind(str, Enum):
    STUCK = "stuck"
    DRIFT = "drift"
    SPIKE = "spike"
    OUT_OF_RANGE = "out_of_range"


@dataclass(frozen=True)
class Anomaly:
    point_id: str
    kind: AnomalyKind
    value: float
    detail: str
    timestamp: datetime


@dataclass
class _Series:
    values: deque[float] = field(default_factory=lambda: deque(maxlen=32))
    baseline: float | None = None


@dataclass
class AnomalyDetector:
    stuck_samples: int = 8
    stuck_epsilon: float = 1e-6
    drift_threshold: float = 6.0
    spike_threshold: float = 12.0
    ranges: dict[str, tuple[float, float]] = field(default_factory=dict)
    dynamic_points: set[str] = field(default_factory=set)
    _series: dict[str, _Series] = field(default_factory=lambda: defaultdict(_Series))

    def observe(self, point_id: str, value: float, timestamp: datetime) -> list[Anomaly]:
        series = self._series[point_id]
        findings: list[Anomaly] = []
        bounds = self.ranges.get(point_id)
        if bounds is not None and (value < bounds[0] or value > bounds[1]):
            findings.append(
                Anomaly(point_id, AnomalyKind.OUT_OF_RANGE, value, f"outside {bounds}", timestamp)
            )
        if series.values:
            delta = abs(value - series.values[-1])
            if delta > self.spike_threshold:
                findings.append(
                    Anomaly(point_id, AnomalyKind.SPIKE, value, f"step {delta:.3f}", timestamp)
                )
        series.values.append(value)
        if series.baseline is None:
            series.baseline = value
        elif abs(value - series.baseline) > self.drift_threshold:
            findings.append(
                Anomaly(
                    point_id,
                    AnomalyKind.DRIFT,
                    value,
                    f"baseline {series.baseline:.3f}",
                    timestamp,
                )
            )
        if (
            point_id in self.dynamic_points
            and len(series.values) >= self.stuck_samples
            and max(series.values) - min(series.values) <= self.stuck_epsilon
        ):
            findings.append(
                Anomaly(point_id, AnomalyKind.STUCK, value, "no change across window", timestamp)
            )
        return findings

    def reset(self, point_id: str | None = None) -> None:
        if point_id is None:
            self._series.clear()
        else:
            self._series.pop(point_id, None)
