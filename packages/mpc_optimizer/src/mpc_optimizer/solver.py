"""Linear receding-horizon dispatch solved with HiGHS via scipy.optimize.linprog."""

from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix

from mpc_optimizer.battery import degradation_cost_usd
from mpc_optimizer.thermal import discretize_2r2c
from mpc_optimizer.types import (
    CostBreakdown,
    DispatchResult,
    DispatchTrajectory,
    MicrogridProblem,
)

CONTROL_NAMES = (
    "p_imp",
    "p_exp",
    "p_ch",
    "p_dis",
    "p_cool",
    "p_heat",
    "p_ev",
    "p_flex",
    "p_chp",
    "q_chp",
    "p_curt",
    "shed1",
    "shed2",
    "shed3",
    "s_lo",
    "s_hi",
)
N_CTRL = len(CONTROL_NAMES)
CTRL_INDEX = {name: i for i, name in enumerate(CONTROL_NAMES)}


@dataclass(frozen=True)
class IndexMap:
    n: int

    def u(self, t: int, name: str) -> int:
        return t * N_CTRL + CTRL_INDEX[name]

    def tz(self, t: int) -> int:
        return self.n * N_CTRL + t

    def tm(self, t: int) -> int:
        return self.n * N_CTRL + (self.n + 1) + t

    def soc(self, t: int) -> int:
        return self.n * N_CTRL + 2 * (self.n + 1) + t

    @property
    def peak(self) -> int:
        return self.n * N_CTRL + 3 * (self.n + 1)

    @property
    def n_vars(self) -> int:
        return self.peak + 1


class _CooBuilder:
    def __init__(self) -> None:
        self.rows: list[int] = []
        self.cols: list[int] = []
        self.data: list[float] = []
        self.rhs: list[float] = []

    def add(self, coeffs: list[tuple[int, float]], rhs: float) -> None:
        r = len(self.rhs)
        for col, val in coeffs:
            if val != 0.0:
                self.rows.append(r)
                self.cols.append(col)
                self.data.append(val)
        self.rhs.append(rhs)

    def matrix(self, n_vars: int) -> tuple[coo_matrix, np.ndarray]:
        n_rows = len(self.rhs)
        if n_rows == 0:
            return coo_matrix((0, n_vars)), np.zeros(0)
        mat = coo_matrix((self.data, (self.rows, self.cols)), shape=(n_rows, n_vars))
        return mat, np.asarray(self.rhs, dtype=float)


def _bounds(problem: MicrogridProblem, idx: IndexMap) -> list[tuple[float | None, float | None]]:
    n = problem.n_steps
    bounds: list[tuple[float | None, float | None]] = [(0.0, None)] * idx.n_vars
    island = problem.mode == "island"
    batt = problem.battery
    for t in range(n):
        bounds[idx.u(t, "p_imp")] = (0.0, 0.0 if island else None)
        bounds[idx.u(t, "p_exp")] = (0.0, 0.0 if island else None)
        bounds[idx.u(t, "p_ch")] = (0.0, batt.p_charge_limit_kw)
        bounds[idx.u(t, "p_dis")] = (0.0, batt.p_discharge_limit_kw)
        bounds[idx.u(t, "p_cool")] = (0.0, problem.hvac.p_cool_max_kw)
        bounds[idx.u(t, "p_heat")] = (0.0, problem.hvac.p_heat_max_kw)
        ev_ub = problem.flex.ev_p_max_kw if problem.flex.ev_available[t] else 0.0
        hp_ub = problem.flex.hp_p_max_kw if problem.flex.hp_available[t] else 0.0
        bounds[idx.u(t, "p_ev")] = (0.0, ev_ub)
        bounds[idx.u(t, "p_flex")] = (0.0, hp_ub)
        bounds[idx.u(t, "p_chp")] = (problem.chp.p_min_kw, problem.chp.p_max_kw)
        bounds[idx.u(t, "q_chp")] = (0.0, problem.chp.heat_to_power_ratio * problem.chp.p_max_kw)
        bounds[idx.u(t, "p_curt")] = (0.0, float(problem.forecast.pv_kw[t]))
        bounds[idx.u(t, "shed1")] = (0.0, float(problem.loads.tier1_kw[t]))
        bounds[idx.u(t, "shed2")] = (0.0, float(problem.loads.tier2_kw[t]))
        bounds[idx.u(t, "shed3")] = (0.0, float(problem.loads.tier3_kw[t]))
        slack_ub = None if problem.allow_comfort_slack else 0.0
        bounds[idx.u(t, "s_lo")] = (0.0, slack_ub)
        bounds[idx.u(t, "s_hi")] = (0.0, slack_ub)
    for t in range(n + 1):
        bounds[idx.tz(t)] = (5.0, 42.0)
        bounds[idx.tm(t)] = (5.0, 42.0)
        lo = batt.soc_min
        if t > 0:
            lo = batt.soc_min if island else max(batt.soc_min, batt.soc_reserve)
        bounds[idx.soc(t)] = (lo, batt.soc_max)
    bounds[idx.tz(0)] = (problem.thermal.t_z0_c, problem.thermal.t_z0_c)
    bounds[idx.tm(0)] = (problem.thermal.t_m0_c, problem.thermal.t_m0_c)
    bounds[idx.soc(0)] = (batt.soc_init, batt.soc_init)
    if not island:
        bounds[idx.soc(n)] = (max(bounds[idx.soc(n)][0] or 0.0, batt.terminal_soc_floor), batt.soc_max)
    bounds[idx.peak] = (problem.tariff.ratchet_kw if not island else 0.0, None)
    return bounds


def _objective(problem: MicrogridProblem, idx: IndexMap) -> np.ndarray:
    n = problem.n_steps
    dt = problem.dt_hours
    c = np.zeros(idx.n_vars)
    prices = problem.tariff.effective_import_usd_per_kwh
    export = problem.tariff.export_usd_per_kwh
    pen = problem.penalties
    island = problem.mode == "island"
    for t in range(n):
        if not island:
            c[idx.u(t, "p_imp")] = float(prices[t]) * dt
            c[idx.u(t, "p_exp")] = -float(export[t]) * dt
        c[idx.u(t, "p_ch")] = problem.battery.degradation_usd_per_kwh * dt
        c[idx.u(t, "p_dis")] = problem.battery.degradation_usd_per_kwh * dt
        c[idx.u(t, "p_chp")] = problem.chp.fuel_usd_per_kwh_e * dt
        c[idx.u(t, "p_curt")] = pen.curtail_usd_per_kwh * dt
        c[idx.u(t, "shed1")] = pen.shed_tier1_usd_per_kwh * dt
        c[idx.u(t, "shed2")] = pen.shed_tier2_usd_per_kwh * dt
        c[idx.u(t, "shed3")] = pen.shed_tier3_usd_per_kwh * dt
        c[idx.u(t, "s_lo")] = pen.comfort_usd_per_deg_step
        c[idx.u(t, "s_hi")] = pen.comfort_usd_per_deg_step
    if not island:
        c[idx.peak] = problem.tariff.demand_usd_per_kw
    return c


def _assemble(problem: MicrogridProblem, idx: IndexMap) -> tuple[_CooBuilder, _CooBuilder]:
    n = problem.n_steps
    dt = problem.dt_hours
    model = discretize_2r2c(problem.thermal, dt)
    ad = model.ad
    bd = model.bd_q
    ed = model.ed_out
    eq = _CooBuilder()
    ub = _CooBuilder()
    batt = problem.battery
    island = problem.mode == "island"

    for t in range(n):
        # Power balance: supply = served load + storage charge + export
        # p_imp + pv - curt + chp + dis + shed = base + cool + heat + ev + flex + ch + exp
        eq.add(
            [
                (idx.u(t, "p_imp"), 1.0),
                (idx.u(t, "p_curt"), -1.0),
                (idx.u(t, "p_chp"), 1.0),
                (idx.u(t, "p_dis"), 1.0),
                (idx.u(t, "shed1"), 1.0),
                (idx.u(t, "shed2"), 1.0),
                (idx.u(t, "shed3"), 1.0),
                (idx.u(t, "p_cool"), -1.0),
                (idx.u(t, "p_heat"), -1.0),
                (idx.u(t, "p_ev"), -1.0),
                (idx.u(t, "p_flex"), -1.0),
                (idx.u(t, "p_ch"), -1.0),
                (idx.u(t, "p_exp"), -1.0),
            ],
            float(problem.loads.total_kw[t] - problem.forecast.pv_kw[t]),
        )

        q_dist = float(problem.forecast.internal_gain_kw[t] + problem.forecast.solar_gain_kw[t])
        t_out = float(problem.forecast.outdoor_temp_c[t])
        cop_c = float(problem.forecast.cop_cool[t])
        cop_h = float(problem.forecast.cop_heat[t])

        # tz[t+1] = ad00 tz[t] + ad01 tm[t] + bd0*(q_dist + cop_h p_heat - cop_c p_cool + q_chp) + ed0 t_out
        eq.add(
            [
                (idx.tz(t + 1), 1.0),
                (idx.tz(t), -ad[0, 0]),
                (idx.tm(t), -ad[0, 1]),
                (idx.u(t, "p_heat"), -bd[0] * cop_h),
                (idx.u(t, "p_cool"), bd[0] * cop_c),
                (idx.u(t, "q_chp"), -bd[0]),
            ],
            bd[0] * q_dist + ed[0] * t_out,
        )
        eq.add(
            [
                (idx.tm(t + 1), 1.0),
                (idx.tz(t), -ad[1, 0]),
                (idx.tm(t), -ad[1, 1]),
                (idx.u(t, "p_heat"), -bd[1] * cop_h),
                (idx.u(t, "p_cool"), bd[1] * cop_c),
                (idx.u(t, "q_chp"), -bd[1]),
            ],
            bd[1] * q_dist + ed[1] * t_out,
        )

        # soc[t+1] - soc[t] - eta_c p_ch dt / E + p_dis dt / (eta_d E) = 0
        eq.add(
            [
                (idx.soc(t + 1), 1.0),
                (idx.soc(t), -1.0),
                (idx.u(t, "p_ch"), -batt.eta_charge * dt / batt.capacity_kwh),
                (idx.u(t, "p_dis"), dt / (batt.eta_discharge * batt.capacity_kwh)),
            ],
            0.0,
        )

        # Comfort on the post-step zone temperature.
        # tz[t+1] + s_lo >= tmin  =>  -tz - s_lo <= -tmin
        ub.add([(idx.tz(t + 1), -1.0), (idx.u(t, "s_lo"), -1.0)], -float(problem.comfort.t_min_c[t]))
        ub.add([(idx.tz(t + 1), 1.0), (idx.u(t, "s_hi"), -1.0)], float(problem.comfort.t_max_c[t]))

        # CHP useful heat cannot exceed recovered heat.
        ub.add(
            [(idx.u(t, "q_chp"), 1.0), (idx.u(t, "p_chp"), -problem.chp.heat_to_power_ratio)],
            0.0,
        )

        if not island:
            ub.add([(idx.u(t, "p_imp"), 1.0), (idx.peak, -1.0)], 0.0)

    ev_need = problem.flex.ev_energy_kwh
    hp_need = problem.flex.hp_energy_kwh
    if ev_need > 0:
        eq_ev = [(idx.u(t, "p_ev"), dt) for t in range(n)]
        # Serve at least the energy target: -sum p dt <= -need
        ub.add([(col, -val) for col, val in eq_ev], -ev_need)
        max_ev = float(np.sum(problem.flex.ev_available) * problem.flex.ev_p_max_kw * dt)
        if ev_need - max_ev > 1e-6:
            raise ValueError("EV energy target exceeds available charging window")
    if hp_need > 0:
        ub.add([(idx.u(t, "p_flex"), -dt) for t in range(n)], -hp_need)
        max_hp = float(np.sum(problem.flex.hp_available) * problem.flex.hp_p_max_kw * dt)
        if hp_need - max_hp > 1e-6:
            raise ValueError("flexible heat-pump energy target exceeds available window")
    return eq, ub


def _extract(problem: MicrogridProblem, idx: IndexMap, x: np.ndarray) -> DispatchTrajectory:
    n = problem.n_steps

    def series(name: str) -> np.ndarray:
        return np.array([x[idx.u(t, name)] for t in range(n)], dtype=float)

    return DispatchTrajectory(
        p_imp_kw=series("p_imp"),
        p_exp_kw=series("p_exp"),
        p_ch_kw=series("p_ch"),
        p_dis_kw=series("p_dis"),
        p_cool_kw=series("p_cool"),
        p_heat_kw=series("p_heat"),
        p_ev_kw=series("p_ev"),
        p_flex_hp_kw=series("p_flex"),
        p_chp_kw=series("p_chp"),
        q_chp_kw=series("q_chp"),
        p_curt_kw=series("p_curt"),
        shed1_kw=series("shed1"),
        shed2_kw=series("shed2"),
        shed3_kw=series("shed3"),
        tz_c=np.array([x[idx.tz(t)] for t in range(n + 1)], dtype=float),
        tm_c=np.array([x[idx.tm(t)] for t in range(n + 1)], dtype=float),
        soc=np.array([x[idx.soc(t)] for t in range(n + 1)], dtype=float),
        comfort_lo_c=series("s_lo"),
        comfort_hi_c=series("s_hi"),
    )


def evaluate_costs(problem: MicrogridProblem, traj: DispatchTrajectory, peak_kw: float) -> CostBreakdown:
    dt = problem.dt_hours
    island = problem.mode == "island"
    if island:
        energy_import = 0.0
        export_credit = 0.0
        demand = 0.0
        five_cp = 0.0
    else:
        energy_import = float(np.sum(problem.tariff.import_usd_per_kwh * traj.p_imp_kw) * dt)
        export_credit = float(np.sum(problem.tariff.export_usd_per_kwh * traj.p_exp_kw) * dt)
        billable_peak = max(peak_kw, problem.tariff.ratchet_kw)
        demand = problem.tariff.demand_usd_per_kw * max(0.0, billable_peak - problem.tariff.ratchet_kw)
        five_cp = float(
            np.sum(problem.tariff.five_cp_mask * problem.tariff.five_cp_adder_usd_per_kwh * traj.p_imp_kw) * dt
        )
    fuel = float(np.sum(traj.p_chp_kw) * dt * problem.chp.fuel_usd_per_kwh_e)
    degradation = degradation_cost_usd(traj.p_ch_kw, traj.p_dis_kw, problem.battery, dt)
    shed = float(
        (
            problem.penalties.shed_tier1_usd_per_kwh * np.sum(traj.shed1_kw)
            + problem.penalties.shed_tier2_usd_per_kwh * np.sum(traj.shed2_kw)
            + problem.penalties.shed_tier3_usd_per_kwh * np.sum(traj.shed3_kw)
        )
        * dt
    )
    comfort = float(
        problem.penalties.comfort_usd_per_deg_step * np.sum(traj.comfort_lo_c + traj.comfort_hi_c)
    )
    total = energy_import - export_credit + demand + five_cp + fuel + degradation
    return CostBreakdown(
        energy_import_usd=energy_import,
        energy_export_credit_usd=export_credit,
        demand_usd=demand,
        five_cp_usd=five_cp,
        fuel_usd=fuel,
        degradation_usd=degradation,
        shed_penalty_usd=shed,
        comfort_penalty_usd=comfort,
        total_usd=total,
    )


def power_balance_residual(problem: MicrogridProblem, traj: DispatchTrajectory) -> np.ndarray:
    served = problem.loads.total_kw - traj.shed1_kw - traj.shed2_kw - traj.shed3_kw
    supply = (
        traj.p_imp_kw
        + problem.forecast.pv_kw
        - traj.p_curt_kw
        + traj.p_chp_kw
        + traj.p_dis_kw
    )
    demand = served + traj.p_cool_kw + traj.p_heat_kw + traj.p_ev_kw + traj.p_flex_hp_kw + traj.p_ch_kw + traj.p_exp_kw
    return supply - demand


def solve_linear_dispatch(problem: MicrogridProblem, *, time_limit_s: float = 2.0) -> DispatchResult:
    idx = IndexMap(problem.n_steps)
    t0 = time.perf_counter()
    eq_b, ub_b = _assemble(problem, idx)
    a_eq, b_eq = eq_b.matrix(idx.n_vars)
    a_ub, b_ub = ub_b.matrix(idx.n_vars)
    result = linprog(
        _objective(problem, idx),
        A_ub=a_ub.tocsc() if a_ub.shape[0] else None,
        b_ub=b_ub if a_ub.shape[0] else None,
        A_eq=a_eq.tocsc() if a_eq.shape[0] else None,
        b_eq=b_eq if a_eq.shape[0] else None,
        bounds=_bounds(problem, idx),
        method="highs",
        options={"time_limit": time_limit_s, "presolve": True},
    )
    elapsed = time.perf_counter() - t0
    if not result.success or result.x is None:
        empty = np.zeros(problem.n_steps)
        empty_state = np.zeros(problem.n_steps + 1)
        traj = DispatchTrajectory(
            p_imp_kw=empty,
            p_exp_kw=empty,
            p_ch_kw=empty,
            p_dis_kw=empty,
            p_cool_kw=empty,
            p_heat_kw=empty,
            p_ev_kw=empty,
            p_flex_hp_kw=empty,
            p_chp_kw=empty,
            q_chp_kw=empty,
            p_curt_kw=empty,
            shed1_kw=empty,
            shed2_kw=empty,
            shed3_kw=empty,
            tz_c=empty_state,
            tm_c=empty_state,
            soc=empty_state,
            comfort_lo_c=empty,
            comfort_hi_c=empty,
        )
        costs = CostBreakdown(0, 0, 0, 0, 0, 0, 0, 0, 0)
        return DispatchResult(
            status="infeasible" if result.status == 2 else "failed",
            success=False,
            objective_usd=float("nan"),
            solve_time_s=elapsed,
            peak_import_kw=float("nan"),
            trajectory=traj,
            costs=costs,
            message=str(result.message),
            n_steps=problem.n_steps,
            dt_hours=problem.dt_hours,
            mode=problem.mode,
        )

    traj = _extract(problem, idx, result.x)
    peak = float(np.max(traj.p_imp_kw)) if problem.mode == "grid" else 0.0
    costs = evaluate_costs(problem, traj, peak)
    return DispatchResult(
        status="optimal",
        success=True,
        objective_usd=float(costs.total_usd + costs.shed_penalty_usd + costs.comfort_penalty_usd),
        solve_time_s=elapsed,
        peak_import_kw=peak,
        trajectory=traj,
        costs=costs,
        message=str(result.message),
        n_steps=problem.n_steps,
        dt_hours=problem.dt_hours,
        mode=problem.mode,
        extras={
            "ev_energy_kwh": float(np.sum(traj.p_ev_kw) * problem.dt_hours),
            "hp_energy_kwh": float(np.sum(traj.p_flex_hp_kw) * problem.dt_hours),
            "soc_final": float(traj.soc[-1]),
            "max_comfort_slack_c": float(np.max(traj.comfort_lo_c + traj.comfort_hi_c)),
            "solver_objective": float(result.fun),
        },
    )
