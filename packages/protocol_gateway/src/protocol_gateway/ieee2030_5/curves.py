"""IEEE 1547 / 2030.5 autonomous curve evaluation and export limiting."""

from __future__ import annotations

from protocol_gateway.exceptions import ValidationError
from protocol_gateway.ieee2030_5.models import CurvePoint, DerControlMode, DerCurve
from protocol_gateway.safety import clamp_value, ClampSpec


def evaluate_curve(curve: DerCurve, x: float) -> float:
    points = curve.points
    if x <= points[0].x:
        return points[0].y
    if x >= points[-1].x:
        return points[-1].y
    for left, right in zip(points, points[1:]):
        if left.x <= x <= right.x:
            span = right.x - left.x
            if span == 0:
                return right.y
            ratio = (x - left.x) / span
            return left.y + ratio * (right.y - left.y)
    raise ValidationError("Curve interpolation failed")


def default_volt_var_curve() -> DerCurve:
    """IEEE 1547 Category B style volt-VAR curve in per-unit voltage and VAR."""

    return DerCurve(
        curve_id="vv-cat-b",
        mode=DerControlMode.VOLT_VAR,
        x_unit="Vpu",
        y_unit="var_pu",
        points=(
            CurvePoint(0.92, 0.44),
            CurvePoint(0.98, 0.0),
            CurvePoint(1.02, 0.0),
            CurvePoint(1.08, -0.44),
        ),
    )


def default_freq_watt_curve() -> DerCurve:
    """Over-frequency droop: full available power until 60.036 Hz, then curtail."""

    return DerCurve(
        curve_id="fw-of",
        mode=DerControlMode.FREQ_WATT,
        x_unit="Hz",
        y_unit="p_pu",
        points=(
            CurvePoint(59.90, 1.0),
            CurvePoint(60.036, 1.0),
            CurvePoint(60.50, 0.0),
            CurvePoint(61.00, 0.0),
        ),
    )


def enforce_export_limit(power_w: float, limit_w: float) -> tuple[float, bool]:
    if limit_w < 0:
        raise ValidationError("Export limit cannot be negative")
    applied, clamped = clamp_value(power_w, ClampSpec(0.0, limit_w, "W"))
    return applied, clamped


def volt_var_setpoint(curve: DerCurve, voltage_pu: float, max_var: float) -> float:
    if max_var < 0:
        raise ValidationError("max_var cannot be negative")
    pu = evaluate_curve(curve, voltage_pu)
    var = pu * max_var
    applied, _ = clamp_value(var, ClampSpec(-max_var, max_var, "var"))
    return applied


def freq_watt_setpoint(curve: DerCurve, frequency_hz: float, available_w: float) -> float:
    if available_w < 0:
        raise ValidationError("available_w cannot be negative")
    pu = evaluate_curve(curve, frequency_hz)
    pu = min(1.0, max(0.0, pu))
    return available_w * pu
