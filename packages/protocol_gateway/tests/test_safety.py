from __future__ import annotations

import pytest

from protocol_gateway.exceptions import SafetyError
from protocol_gateway.safety import ClampSpec, clamp_named, clamp_value, fallback_for


def test_clamp_saturates_soft_limits() -> None:
    applied, clamped = clamp_value(92.0, ClampSpec(60.0, 85.0, "degF"))
    assert applied == 85.0
    assert clamped is True


def test_clamp_passes_in_range_value() -> None:
    applied, clamped = clamp_named("thermostat.zone_setpoint_f", 73.5)
    assert applied == 73.5
    assert clamped is False


def test_hard_clamp_rejects_bess_soc() -> None:
    with pytest.raises(SafetyError):
        clamp_named("bess_soc_pct", 2.0)


def test_named_export_limit_clamps_negative() -> None:
    applied, clamped = clamp_named("inverter.export_w", -10.0)
    assert applied == 0.0
    assert clamped is True


def test_fallback_lookup_for_qualified_point() -> None:
    assert fallback_for("lighting.lighting_pct") == 80.0
    assert fallback_for("unknown.point") is None
