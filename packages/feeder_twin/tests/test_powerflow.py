import math

from feeder_twin.network import build_two_bus_feeder
from feeder_twin.powerflow import (
    kirchhoff_residuals,
    solve_distflow,
    solve_lindistflow,
    voltage_profile_drops_downstream,
)
from feeder_twin.types import SolverKind


def test_lindistflow_kirchhoff_power_balance(maryland):
    result = solve_lindistflow(maryland)
    assert result.converged
    residual = kirchhoff_residuals(maryland, result)
    assert residual["max_kcl_kw"] < 1e-6
    assert residual["global_balance_kw"] < 1e-6


def test_distflow_kirchhoff_and_losses(maryland):
    result = solve_distflow(maryland)
    assert result.converged
    residual = kirchhoff_residuals(maryland, result)
    assert residual["max_kcl_kw"] < 1e-3
    assert residual["global_balance_kw"] < 1e-3
    assert result.total_loss_kw > 0.0
    served = sum(b.p_kw for b in maryland.buses)
    assert math.isclose(result.slack_p_kw, served + result.total_loss_kw, rel_tol=0, abs_tol=1e-3)


def test_two_bus_voltage_drop_matches_lindistflow_identity(two_bus):
    result = solve_lindistflow(two_bus)
    z_base = two_bus.z_base_ohm()
    r = two_bus.branches[0].r_ohm / z_base
    x = two_bus.branches[0].x_ohm / z_base
    p = two_bus.buses[1].p_kw / 1000.0
    q = two_bus.buses[1].q_kvar / 1000.0
    v2 = 1.0 - 2.0 * (r * p + x * q)
    assert math.isclose(result.bus_voltage(1) ** 2, v2, rel_tol=0, abs_tol=1e-9)


def test_voltage_drop_under_import(maryland):
    result = solve_distflow(maryland)
    path = [0, 1, 2, 4]
    building = next(b.idx for b in maryland.buses if b.kind.value == "smart_building")
    path.append(building)
    assert result.bus_voltage(building) < result.bus_voltage(0)
    assert voltage_profile_drops_downstream(result, [0, 1, 2])


def test_voltage_rises_and_flow_reverses_under_export(maryland):
    imported = solve_distflow(maryland)
    building = next(b for b in maryland.buses if b.kind.value == "smart_building")
    p = {b.idx: b.p_kw for b in maryland.buses}
    q = {b.idx: b.q_kvar for b in maryland.buses}
    # Neighborhood plus building export surplus back toward the substation.
    for bus in maryland.customer_buses():
        p[bus.idx] = -abs(bus.p_kw) * 0.85
        q[bus.idx] = bus.q_kvar * 0.15
    p[building.idx] = -1400.0
    exported = maryland.with_injections(p, q)
    result = solve_distflow(exported)
    assert result.converged
    assert result.reverse_power_flow
    assert result.slack_p_kw < 0.0
    assert result.bus_voltage(building.idx) > imported.bus_voltage(building.idx)


def test_solver_dispatch(maryland):
    a = solve_distflow(maryland)
    from feeder_twin.powerflow import solve_power_flow

    b = solve_power_flow(maryland, solver=SolverKind.DISTFLOW)
    assert math.isclose(a.min_v_pu, b.min_v_pu, abs_tol=1e-12)
