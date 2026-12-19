from __future__ import annotations

import pytest

from protocol_gateway.hil.simulator import HilSimulator
from protocol_gateway.ieee2030_5.adapter import Ieee2030_5Adapter
from protocol_gateway.ieee2030_5.codec import encode_der_control_list, parse_der_controls
from protocol_gateway.ieee2030_5.curves import (
    default_freq_watt_curve,
    default_volt_var_curve,
    enforce_export_limit,
    evaluate_curve,
    freq_watt_setpoint,
    volt_var_setpoint,
)
from protocol_gateway.ieee2030_5.models import DerAsset, DerControl, DerControlMode


def test_volt_var_curve_deadband_and_extremes() -> None:
    curve = default_volt_var_curve()
    assert evaluate_curve(curve, 1.00) == pytest.approx(0.0)
    assert volt_var_setpoint(curve, 0.92, 10_000) == pytest.approx(4400.0)
    assert volt_var_setpoint(curve, 1.08, 10_000) == pytest.approx(-4400.0)
    mid = volt_var_setpoint(curve, 1.05, 10_000)
    assert -4400.0 < mid < 0.0


def test_freq_watt_curtails_on_overfrequency() -> None:
    curve = default_freq_watt_curve()
    assert freq_watt_setpoint(curve, 60.00, 20_000) == pytest.approx(20_000)
    curtailed = freq_watt_setpoint(curve, 60.268, 20_000)
    assert 0 < curtailed < 20_000
    assert freq_watt_setpoint(curve, 60.50, 20_000) == pytest.approx(0.0)


def test_export_limit_enforcement() -> None:
    applied, clamped = enforce_export_limit(25_000, 12_000)
    assert applied == 12_000
    assert clamped is True
    applied, clamped = enforce_export_limit(8_000, 12_000)
    assert applied == 8_000
    assert clamped is False


def test_der_control_xml_roundtrip() -> None:
    controls = [
        DerControl("c1", "inv-1", DerControlMode.MAX_LIM_W, value=15000),
        DerControl("c2", "inv-1", DerControlMode.VOLT_VAR, curve=default_volt_var_curve()),
    ]
    parsed = parse_der_controls(encode_der_control_list(controls))
    assert parsed[0].value == 15000
    assert parsed[1].curve is not None
    assert parsed[1].curve.points[0].x == pytest.approx(0.92)


def test_adapter_enforces_curves_and_fleet_limit(simulator: HilSimulator) -> None:
    assets = {
        "inv-1": DerAsset("inv-1", 25_000, 15_000, 20_000, measured_w=18_000, measured_v_pu=1.06, measured_hz=60.2),
        "inv-2": DerAsset("inv-2", 25_000, 15_000, 20_000, measured_w=16_000, measured_v_pu=1.06, measured_hz=60.2),
        "inv-3": DerAsset("inv-3", 25_000, 15_000, 20_000, measured_w=17_000, measured_v_pu=1.06, measured_hz=60.2),
    }
    simulator.sep.replace_controls(
        [
            DerControl("lim-1", "inv-1", DerControlMode.MAX_LIM_W, value=10_000),
            DerControl("vv-1", "inv-1", DerControlMode.VOLT_VAR, curve=default_volt_var_curve()),
            DerControl("fw-1", "inv-1", DerControlMode.FREQ_WATT, curve=default_freq_watt_curve()),
            DerControl("lim-2", "inv-2", DerControlMode.MAX_LIM_W, value=10_000),
            DerControl("lim-3", "inv-3", DerControlMode.MAX_LIM_W, value=10_000),
            DerControl("fleet", "fleet", DerControlMode.MAX_LIM_W, value=18_000),
        ]
    )
    adapter = Ieee2030_5Adapter(simulator.sep.base_url, assets)
    adapter.connect()
    dispatch = adapter.apply_controls()
    assert dispatch["inv-1"].active_power_w <= 10_000
    assert dispatch["inv-1"].reactive_power_var < 0
    assert sum(item.active_power_w for item in dispatch.values()) <= 18_000 + 1e-6
    fleet = adapter.dispatch_fleet(12_000)
    assert sum(item.active_power_w for item in fleet.values()) == pytest.approx(12_000)
    assert all(item.active_power_w <= 20_000 for item in fleet.values())
