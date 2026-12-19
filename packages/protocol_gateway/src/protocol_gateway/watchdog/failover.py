"""Edge watchdog and failover state machine."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum

from protocol_gateway.safety import SAFE_FALLBACKS, fallback_for
from protocol_gateway.types import Quality, TelemetryPoint
from protocol_gateway.watchdog.anomaly import Anomaly, AnomalyDetector


class FailoverState(str, Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    FAILOVER = "failover"
    RECOVERY = "recovery"


@dataclass(frozen=True)
class WatchdogSnapshot:
    state: FailoverState
    missed_heartbeats: dict[str, int]
    quarantined: tuple[str, ...]
    anomalies: tuple[Anomaly, ...]
    fallbacks: dict[str, float]


@dataclass
class EdgeWatchdog:
    heartbeat_timeout: timedelta = timedelta(seconds=3)
    stale_after: timedelta = timedelta(seconds=5)
    degrade_after_misses: int = 1
    failover_after_misses: int = 3
    recover_after_beats: int = 2
    detector: AnomalyDetector = field(default_factory=AnomalyDetector)
    state: FailoverState = FailoverState.HEALTHY
    _last_heartbeat: dict[str, datetime] = field(default_factory=dict)
    _misses: dict[str, int] = field(default_factory=dict)
    _recover_beats: int = 0
    _telemetry: dict[str, TelemetryPoint] = field(default_factory=dict)
    _quarantined: set[str] = field(default_factory=set)
    _anomalies: list[Anomaly] = field(default_factory=list)

    def register(self, device_id: str, now: datetime) -> None:
        self._last_heartbeat[device_id] = now
        self._misses[device_id] = 0

    def observe_heartbeat(self, device_id: str, now: datetime, alive: bool) -> None:
        if alive:
            self._last_heartbeat[device_id] = now
            self._misses[device_id] = 0
        else:
            self._misses[device_id] = self._misses.get(device_id, 0) + 1

    def observe_telemetry(self, point: TelemetryPoint) -> TelemetryPoint:
        self._telemetry[point.point_id] = point
        findings = self.detector.observe(point.point_id, point.value, point.timestamp)
        self._anomalies.extend(findings)
        if findings:
            self._quarantined.add(point.point_id)
            return TelemetryPoint(
                point_id=point.point_id,
                value=point.value,
                unit=point.unit,
                timestamp=point.timestamp,
                quality=Quality.QUARANTINED,
                source=point.source,
                asset_id=point.asset_id,
            )
        return point

    def tick(self, now: datetime) -> WatchdogSnapshot:
        for device_id, last in list(self._last_heartbeat.items()):
            if now - last > self.heartbeat_timeout:
                self._misses[device_id] = max(self._misses.get(device_id, 0), 1)
                # Count elapsed timeout windows as additional misses.
                overdue = int((now - last) / self.heartbeat_timeout)
                self._misses[device_id] = max(self._misses[device_id], overdue)

        for point_id, point in list(self._telemetry.items()):
            if now - point.timestamp > self.stale_after:
                self._quarantined.add(point_id)
                self._telemetry[point_id] = TelemetryPoint(
                    point_id=point.point_id,
                    value=point.value,
                    unit=point.unit,
                    timestamp=point.timestamp,
                    quality=Quality.STALE,
                    source=point.source,
                    asset_id=point.asset_id,
                )

        worst = max(self._misses.values(), default=0)
        healthy_links = all(miss == 0 for miss in self._misses.values()) and not self._quarantined

        if worst >= self.failover_after_misses:
            self.state = FailoverState.FAILOVER
            self._recover_beats = 0
        elif self.state == FailoverState.FAILOVER:
            if healthy_links:
                self._recover_beats += 1
                self.state = FailoverState.RECOVERY
            else:
                self.state = FailoverState.FAILOVER
        elif self.state == FailoverState.RECOVERY:
            if healthy_links:
                self._recover_beats += 1
                if self._recover_beats >= self.recover_after_beats:
                    self.state = FailoverState.HEALTHY
                    self._recover_beats = 0
            else:
                self.state = FailoverState.DEGRADED
                self._recover_beats = 0
        elif worst >= self.degrade_after_misses or self._quarantined:
            self.state = FailoverState.DEGRADED
        else:
            self.state = FailoverState.HEALTHY

        snapshot = WatchdogSnapshot(
            state=self.state,
            missed_heartbeats=dict(self._misses),
            quarantined=tuple(sorted(self._quarantined)),
            anomalies=tuple(self._anomalies[-32:]),
            fallbacks=self.fallback_setpoints() if self.state == FailoverState.FAILOVER else {},
        )
        return snapshot

    def fallback_setpoints(self) -> dict[str, float]:
        values = dict(SAFE_FALLBACKS)
        for point_id in list(self._telemetry) + list(self._quarantined):
            fallback = fallback_for(point_id)
            if fallback is not None:
                values[point_id] = fallback
        return values

    def usable(self, point_id: str) -> bool:
        return point_id not in self._quarantined and self.state != FailoverState.FAILOVER

    def clear_quarantine(self, point_id: str) -> None:
        self._quarantined.discard(point_id)
        self.detector.reset(point_id)
