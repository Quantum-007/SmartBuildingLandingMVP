from __future__ import annotations

from datetime import timedelta

from protocol_gateway.clock import FakeClock
from protocol_gateway.types import ProtocolKind, Quality, TelemetryPoint
from protocol_gateway.watchdog.anomaly import AnomalyDetector, AnomalyKind
from protocol_gateway.watchdog.failover import EdgeWatchdog, FailoverState


def _point(clock: FakeClock, point_id: str, value: float) -> TelemetryPoint:
    return TelemetryPoint(
        point_id=point_id,
        value=value,
        unit="degF",
        timestamp=clock.now(),
        quality=Quality.GOOD,
        source=ProtocolKind.BACNET_IP,
        asset_id="thermostat",
    )


def test_stuck_sensor_is_detected(clock: FakeClock) -> None:
    detector = AnomalyDetector(stuck_samples=5)
    detector.dynamic_points.add("thermostat.zone_temp_f")
    findings = []
    for _ in range(5):
        findings = detector.observe("thermostat.zone_temp_f", 73.8, clock.now())
        clock.advance(1)
    assert any(item.kind == AnomalyKind.STUCK for item in findings)


def test_drift_and_spike_detection(clock: FakeClock) -> None:
    detector = AnomalyDetector(drift_threshold=3.0, spike_threshold=5.0)
    detector.observe("meter.kw", 40.0, clock.now())
    drift = detector.observe("meter.kw", 44.5, clock.now())
    assert any(item.kind == AnomalyKind.DRIFT for item in drift)
    spike = detector.observe("meter.kw", 60.0, clock.now())
    assert any(item.kind == AnomalyKind.SPIKE for item in spike)


def test_watchdog_failover_and_recovery(clock: FakeClock) -> None:
    watchdog = EdgeWatchdog(
        heartbeat_timeout=timedelta(seconds=2),
        stale_after=timedelta(seconds=4),
        failover_after_misses=3,
        recover_after_beats=2,
    )
    watchdog.register("ahu", clock.now())
    watchdog.observe_telemetry(_point(clock, "thermostat.zone_temp_f", 73.8))
    healthy = watchdog.tick(clock.now())
    assert healthy.state == FailoverState.HEALTHY

    clock.advance(3)
    degraded = watchdog.tick(clock.now())
    assert degraded.state in {FailoverState.DEGRADED, FailoverState.FAILOVER}

    clock.advance(6)
    failed = watchdog.tick(clock.now())
    assert failed.state == FailoverState.FAILOVER
    assert failed.fallbacks["lighting_pct"] == 80.0
    assert "thermostat.zone_temp_f" in failed.quarantined

    watchdog.observe_heartbeat("ahu", clock.now(), True)
    watchdog.clear_quarantine("thermostat.zone_temp_f")
    watchdog.observe_telemetry(_point(clock, "thermostat.zone_temp_f", 74.1))
    recovering = watchdog.tick(clock.now())
    assert recovering.state in {FailoverState.RECOVERY, FailoverState.HEALTHY}
    watchdog.observe_heartbeat("ahu", clock.now(), True)
    restored = watchdog.tick(clock.now())
    assert restored.state == FailoverState.HEALTHY


def test_stale_telemetry_is_quarantined(clock: FakeClock) -> None:
    watchdog = EdgeWatchdog(stale_after=timedelta(seconds=2))
    watchdog.register("meter", clock.now())
    watchdog.observe_telemetry(_point(clock, "meter.kw", 41.0))
    clock.advance(3)
    watchdog.observe_heartbeat("meter", clock.now(), True)
    snapshot = watchdog.tick(clock.now())
    assert "meter.kw" in snapshot.quarantined
    assert watchdog.usable("meter.kw") is False
