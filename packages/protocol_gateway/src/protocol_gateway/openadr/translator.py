"""Translate OpenADR load-shed targets into building and DER actions."""

from __future__ import annotations

from dataclasses import dataclass

from protocol_gateway.openadr.models import DrEvent
from protocol_gateway.safety import clamp_named


@dataclass(frozen=True)
class LoadShedPlan:
    event_id: str
    target_kw: float
    lighting_pct: float
    zone_setpoint_f: float
    evse_current_a: float
    bess_power_w: float
    inverter_export_w: float
    estimated_shed_kw: float


def translate_load_shed(
    event: DrEvent,
    *,
    baseline_lighting_pct: float = 90.0,
    baseline_setpoint_f: float = 74.0,
    baseline_evse_a: float = 32.0,
    bess_available_w: float = 150_000.0,
    inverter_available_w: float = 80_000.0,
) -> LoadShedPlan:
    """Allocate a kW shed across EVSE, lighting, HVAC, BESS, and PV export."""

    remaining = max(0.0, event.shed_kw())
    estimated = 0.0

    # 1. Pause EV charging first: ~7.2 kW at 32 A / 240 V.
    evse_kw = min(remaining, baseline_evse_a * 240.0 / 1000.0)
    evse_current = 0.0 if evse_kw > 0 else baseline_evse_a
    remaining -= evse_kw
    estimated += evse_kw

    # 2. Dim lighting up to 30 percentage points, ~0.15 kW per point on a panel.
    lighting_cut = min(30.0, remaining / 0.15) if remaining > 0 else 0.0
    lighting_pct, _ = clamp_named("lighting_pct", baseline_lighting_pct - lighting_cut)
    lighting_kw = (baseline_lighting_pct - lighting_pct) * 0.15
    remaining -= lighting_kw
    estimated += lighting_kw

    # 3. Raise cooling setpoint up to 4 F, ~8 kW per degree for a mid-size building.
    degrees = min(4.0, remaining / 8.0) if remaining > 0 else 0.0
    zone_setpoint, _ = clamp_named("zone_setpoint_f", baseline_setpoint_f + degrees)
    hvac_kw = (zone_setpoint - baseline_setpoint_f) * 8.0
    remaining -= hvac_kw
    estimated += hvac_kw

    # 4. Discharge BESS, then curtail export / hold PV for local serve.
    bess_power = min(remaining * 1000.0, bess_available_w) if remaining > 0 else 0.0
    bess_power, _ = clamp_named("bess_power_w", bess_power)
    remaining -= bess_power / 1000.0
    estimated += bess_power / 1000.0

    inverter_export = max(0.0, inverter_available_w - max(0.0, remaining) * 1000.0)
    inverter_export, _ = clamp_named("inverter_export_w", inverter_export)

    return LoadShedPlan(
        event_id=event.event_id,
        target_kw=event.shed_kw(),
        lighting_pct=lighting_pct,
        zone_setpoint_f=zone_setpoint,
        evse_current_a=evse_current,
        bess_power_w=bess_power,
        inverter_export_w=inverter_export,
        estimated_shed_kw=estimated,
    )
