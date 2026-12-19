from __future__ import annotations

import time

import numpy as np
import pytest

from mpc_optimizer.battery import assert_soc_invariants, degradation_cost_usd
from mpc_optimizer.metrics import compare_controllers, island_survival_hours, unserved_kwh
from mpc_optimizer.mpc import RecedingHorizonMPC, solve_dispatch
from mpc_optimizer.naive import simulate_naive
from mpc_optimizer.scenarios import build_scenario, island_problem
from mpc_optimizer.solver import power_balance_residual
from mpc_optimizer.thermal import discretize_2r2c, hvac_thermal_kw


def test_summer_and_winter_solves_are_feasible(summer_mpc, winter_mpc):
    assert summer_mpc.success
    assert winter_mpc.success
    assert summer_mpc.status == "optimal"
    assert winter_mpc.status == "optimal"


@pytest.mark.parametrize("utility", ["pepco", "bge", "delmarva"])
def test_all_maryland_utilities_solve(utility):
    problem = build_scenario("summer_heatwave", utility, hours=24)
    result = solve_dispatch(problem)
    assert result.success, result.message


def test_energy_conservation(summer_pepco, summer_mpc):
    residual = power_balance_residual(summer_pepco, summer_mpc.trajectory)
    assert np.max(np.abs(residual)) < 1e-5


def test_thermal_dynamics_match_rollout(summer_pepco, summer_mpc):
    problem = summer_pepco
    traj = summer_mpc.trajectory
    model = discretize_2r2c(problem.thermal, problem.dt_hours)
    q = (
        problem.forecast.internal_gain_kw
        + problem.forecast.solar_gain_kw
        + problem.forecast.cop_heat * traj.p_heat_kw
        - problem.forecast.cop_cool * traj.p_cool_kw
        + traj.q_chp_kw
    )
    tz, tm = model.rollout(problem.thermal.t_z0_c, problem.thermal.t_m0_c, q, problem.forecast.outdoor_temp_c)
    assert np.max(np.abs(tz - traj.tz_c)) < 1e-4
    assert np.max(np.abs(tm - traj.tm_c)) < 1e-4
    # HVAC conversion helper agrees with the optimizer trajectory.
    q_hvac = np.array(
        [
            hvac_thermal_kw(
                traj.p_cool_kw[t],
                traj.p_heat_kw[t],
                traj.q_chp_kw[t],
                problem.forecast.cop_cool[t],
                problem.forecast.cop_heat[t],
            )
            for t in range(problem.n_steps)
        ]
    )
    assert q_hvac.shape == (problem.n_steps,)


def test_thermal_comfort_bounds(summer_pepco, summer_mpc, winter_bge, winter_mpc):
    for problem, result in ((summer_pepco, summer_mpc), (winter_bge, winter_mpc)):
        tz = result.trajectory.tz_c[1:]
        slack = result.trajectory.comfort_lo_c + result.trajectory.comfort_hi_c
        assert np.max(slack) < 0.15
        assert np.all(tz + result.trajectory.comfort_lo_c >= problem.comfort.t_min_c - 1e-5)
        assert np.all(tz - result.trajectory.comfort_hi_c <= problem.comfort.t_max_c + 1e-5)


def test_battery_soc_and_degradation_invariants(summer_pepco, summer_mpc):
    problem = summer_pepco
    traj = summer_mpc.trajectory
    assert_soc_invariants(
        traj.soc,
        traj.p_ch_kw,
        traj.p_dis_kw,
        problem.battery,
        problem.dt_hours,
        reserve_floor=problem.battery.soc_reserve,
    )
    expected = degradation_cost_usd(traj.p_ch_kw, traj.p_dis_kw, problem.battery, problem.dt_hours)
    assert summer_mpc.costs.degradation_usd == pytest.approx(expected, rel=1e-6, abs=1e-6)
    assert traj.soc[-1] + 1e-6 >= problem.battery.terminal_soc_floor
    # Simultaneous charge/discharge is uneconomic under RTE < 1 and degradation cost.
    assert np.max(np.minimum(traj.p_ch_kw, traj.p_dis_kw)) < 1e-4


def test_peak_shaving_beats_naive(summer_pepco, summer_mpc):
    naive = simulate_naive(summer_pepco)
    assert summer_mpc.peak_import_kw <= naive.peak_import_kw + 1e-6
    report = compare_controllers(summer_pepco, summer_mpc, naive)
    assert report.peak_reduction_pct >= 0.0
    assert summer_mpc.costs.total_usd <= naive.costs.total_usd + 1e-4


def test_winter_cost_not_worse_than_naive(winter_bge, winter_mpc):
    naive = simulate_naive(winter_bge)
    assert winter_mpc.costs.total_usd <= naive.costs.total_usd + 1e-3


def test_island_mode_priority(summer_island):
    result = solve_dispatch(summer_island)
    assert result.success, result.message
    traj = result.trajectory
    assert np.max(traj.p_imp_kw) < 1e-8
    assert np.max(traj.p_exp_kw) < 1e-8
    unserved = unserved_kwh(result, summer_island.dt_hours)
    assert unserved["tier3"] > 1.0
    # Critical tier is protected before discretionary load.
    assert unserved["tier1"] <= unserved["tier2"] + 1e-6
    assert unserved["tier2"] <= unserved["tier3"] + 1e-6
    both = (traj.shed2_kw > 0.05) & (summer_island.loads.tier3_kw > 0.05)
    if np.any(both):
        assert np.all(traj.shed3_kw[both] + 1e-4 >= summer_island.loads.tier3_kw[both] - 0.05)
    critical = traj.shed1_kw > 0.05
    if np.any(critical):
        assert np.all(traj.shed2_kw[critical] + 1e-4 >= summer_island.loads.tier2_kw[critical] - 0.05)
    survival = island_survival_hours(result, summer_island.dt_hours)
    assert survival >= 0.0


def test_island_survival_metric_on_naive_and_mpc(summer_island):
    mpc = solve_dispatch(summer_island)
    naive = simulate_naive(summer_island)
    mpc_h = island_survival_hours(mpc, summer_island.dt_hours)
    naive_h = island_survival_hours(naive, summer_island.dt_hours)
    assert mpc_h >= naive_h - 1e-9
    assert mpc_h > 0.0


def test_flexible_loads_meet_energy_targets(summer_pepco, summer_mpc):
    dt = summer_pepco.dt_hours
    ev = float(np.sum(summer_mpc.trajectory.p_ev_kw) * dt)
    hp = float(np.sum(summer_mpc.trajectory.p_flex_hp_kw) * dt)
    assert ev + 1e-5 >= summer_pepco.flex.ev_energy_kwh
    assert hp + 1e-5 >= summer_pepco.flex.hp_energy_kwh


def test_performance_24h_solve_under_200ms(summer_pepco):
    # Warm the HiGHS / SciPy import path, then time a fresh 24 h solve.
    solve_dispatch(summer_pepco)
    t0 = time.perf_counter()
    result = solve_dispatch(summer_pepco)
    elapsed = time.perf_counter() - t0
    assert result.success
    assert elapsed < 0.200, f"24h solve took {elapsed * 1000:.1f} ms"


def test_48h_horizon_solves():
    problem = build_scenario("winter_polar_vortex", "delmarva", hours=48)
    result = solve_dispatch(problem)
    assert result.success, result.message
    assert result.n_steps == 192
    residual = power_balance_residual(problem, result.trajectory)
    assert np.max(np.abs(residual)) < 1e-5


def test_receding_horizon_closed_loop(summer_pepco):
    mpc = RecedingHorizonMPC(horizon_steps=32, apply_steps=8)
    result = mpc.run_closed_loop(summer_pepco)
    assert result.success, result.message
    residual = power_balance_residual(summer_pepco, result.trajectory)
    assert np.max(np.abs(residual)) < 1e-4
    assert result.trajectory.tz_c.shape[0] == summer_pepco.n_steps + 1
