"""Equipment-safe clamping and interlocks for supervisory writes."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from protocol_gateway.exceptions import SafetyError


@dataclass(frozen=True)
class ClampSpec:
    minimum: float
    maximum: float
    unit: str = ""
    hard: bool = False

    def __post_init__(self) -> None:
        if self.minimum > self.maximum:
            raise ValueError("ClampSpec minimum cannot exceed maximum")


# Conservative Maryland mixed-use building and neighborhood DER limits.
DEFAULT_CLAMPS: Mapping[str, ClampSpec] = {
    "zone_setpoint_f": ClampSpec(60.0, 85.0, "degF"),
    "supply_air_setpoint_f": ClampSpec(50.0, 70.0, "degF"),
    "chw_setpoint_f": ClampSpec(40.0, 55.0, "degF"),
    "damper_pct": ClampSpec(0.0, 100.0, "%"),
    "fan_pct": ClampSpec(0.0, 100.0, "%"),
    "lighting_pct": ClampSpec(0.0, 100.0, "%"),
    "vav_airflow_cfm": ClampSpec(0.0, 2500.0, "cfm"),
    "chiller_load_pct": ClampSpec(0.0, 100.0, "%"),
    "inverter_export_w": ClampSpec(0.0, 250_000.0, "W"),
    "inverter_var": ClampSpec(-150_000.0, 150_000.0, "var"),
    "bess_power_w": ClampSpec(-500_000.0, 500_000.0, "W"),
    "bess_soc_pct": ClampSpec(5.0, 95.0, "%", hard=True),
    "evse_current_a": ClampSpec(0.0, 80.0, "A"),
    "meter_kw": ClampSpec(-5_000.0, 5_000.0, "kW"),
}


SAFE_FALLBACKS: Mapping[str, float] = {
    "zone_setpoint_f": 75.0,
    "supply_air_setpoint_f": 55.0,
    "chw_setpoint_f": 44.0,
    "damper_pct": 30.0,
    "fan_pct": 40.0,
    "lighting_pct": 80.0,
    "inverter_export_w": 0.0,
    "inverter_var": 0.0,
    "bess_power_w": 0.0,
    "evse_current_a": 0.0,
}


def clamp_value(value: float, spec: ClampSpec) -> tuple[float, bool]:
    """Return ``(applied, clamped)``. Hard specs raise instead of saturating."""

    if value != value:  # NaN
        raise SafetyError("Refusing to write NaN")
    if spec.hard and (value < spec.minimum or value > spec.maximum):
        raise SafetyError(
            f"Value {value} {spec.unit} is outside hard limits "
            f"[{spec.minimum}, {spec.maximum}]"
        )
    if value < spec.minimum:
        return spec.minimum, True
    if value > spec.maximum:
        return spec.maximum, True
    return float(value), False


def clamp_named(point_id: str, value: float, clamps: Mapping[str, ClampSpec] | None = None) -> tuple[float, bool]:
    table = clamps if clamps is not None else DEFAULT_CLAMPS
    normalized = point_id.replace(".", "_")
    spec = table.get(point_id) or table.get(normalized)
    if spec is None:
        # Fall back to suffix matching so asset-qualified ids still clamp.
        for key, candidate in table.items():
            if (
                point_id.endswith(key)
                or point_id.endswith("." + key)
                or normalized.endswith(key)
            ):
                spec = candidate
                break
    if spec is None:
        return float(value), False
    return clamp_value(value, spec)


def fallback_for(point_id: str) -> float | None:
    if point_id in SAFE_FALLBACKS:
        return SAFE_FALLBACKS[point_id]
    normalized = point_id.replace(".", "_")
    if normalized in SAFE_FALLBACKS:
        return SAFE_FALLBACKS[normalized]
    for key, value in SAFE_FALLBACKS.items():
        if point_id.endswith(key) or point_id.endswith("." + key) or normalized.endswith(key):
            return value
    return None
