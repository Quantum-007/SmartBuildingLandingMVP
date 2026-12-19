"""IEEE 1366-style reliability and power-quality metrics."""

from __future__ import annotations

from feeder_twin.types import ResilienceMetrics


def reliability_metrics(
    customer_interruptions: float,
    customer_minutes: float,
    total_customers: float,
    voltage_violation_hours: float,
    observed_bus_hours: float,
    unserved_energy_kwh: float,
    critical_up_hours: float,
    critical_total_hours: float,
) -> ResilienceMetrics:
    n = max(total_customers, 1.0)
    saidi = customer_minutes / n
    saifi = customer_interruptions / n
    viol_rate = voltage_violation_hours / max(observed_bus_hours, 1.0)
    uptime = 100.0 * critical_up_hours / max(critical_total_hours, 1.0)
    return ResilienceMetrics(
        saidi_minutes=saidi,
        saifi=saifi,
        voltage_violation_rate=viol_rate,
        unserved_energy_kwh=unserved_energy_kwh,
        critical_node_uptime_pct=uptime,
    )


def improvement_pct(baseline: float, twin: float) -> float:
    if abs(baseline) < 1e-12:
        return 0.0 if abs(twin) < 1e-12 else 100.0
    return 100.0 * (baseline - twin) / abs(baseline)
