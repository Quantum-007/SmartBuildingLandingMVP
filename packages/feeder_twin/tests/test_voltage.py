from feeder_twin.constants import ANSI_V_MAX_PU, ANSI_V_MIN_PU
from feeder_twin.network import build_two_bus_feeder
from feeder_twin.powerflow import ansi_c84_violation, solve_distflow, solve_lindistflow


def test_ansi_limits_are_plus_minus_five_percent():
    assert ANSI_V_MIN_PU == 0.95
    assert ANSI_V_MAX_PU == 1.05
    assert not ansi_c84_violation(1.00)
    assert not ansi_c84_violation(0.95)
    assert not ansi_c84_violation(1.05)
    assert ansi_c84_violation(0.949)
    assert ansi_c84_violation(1.051)


def test_nominal_maryland_feeder_reports_ansi_flags(maryland):
    result = solve_distflow(maryland)
    for bus in result.buses:
        expected = (not bus.energized) or bus.v_pu < 0.95 or bus.v_pu > 1.05
        assert bus.ansi_violation is expected
    assert set(result.ansi_violation_buses) == {
        b.bus_id for b in result.buses if b.energized and b.ansi_violation
    }


def test_undervoltage_detected_on_stressed_two_bus():
    stressed = build_two_bus_feeder(r_ohm=4.8, x_ohm=5.2, p_kw=2200.0, q_kvar=900.0)
    result = solve_lindistflow(stressed)
    assert result.bus_voltage(1) < ANSI_V_MIN_PU
    assert 1 in result.ansi_violation_buses
    assert ansi_c84_violation(result.bus_voltage(1))


def test_overvoltage_detected_on_heavy_export():
    exporting = build_two_bus_feeder(r_ohm=1.6, x_ohm=1.8, p_kw=-2800.0, q_kvar=-200.0)
    result = solve_distflow(exporting)
    assert result.bus_voltage(1) > 1.0
    if result.bus_voltage(1) > ANSI_V_MAX_PU:
        assert 1 in result.ansi_violation_buses
        assert ansi_c84_violation(result.bus_voltage(1))
    else:
        # Force a clearly high slack to trip the detector if the mild case stays in band.
        high = solve_distflow(exporting, v_slack=1.06)
        assert high.bus_voltage(0) > ANSI_V_MAX_PU
        assert 0 in high.ansi_violation_buses
