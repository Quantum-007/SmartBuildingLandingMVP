"""Cost, peak, comfort, and island-survival metrics."""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np

from mpc_optimizer.scenarios import island_problem
from mpc_optimizer.types import DispatchResult, MicrogridProblem


@dataclass
class ComparisonReport:
    scenario: str
    utility: str
    mpc_cost_usd: float
    naive_cost_usd: float
    cost_savings_pct: float
    mpc_peak_kw: float
    naive_peak_kw: float
    peak_reduction_pct: float
    mpc_island_survival_h: float
    naive_island_survival_h: float
    mpc_solve_time_s: float
    naive_solve_time_s: float
    mpc_unserved_tier1_kwh: float
    naive_unserved_tier1_kwh: float

    def as_dict(self) -> dict[str, float | str]:
        return asdict(self)


def unserved_kwh(result: DispatchResult, dt_hours: float) -> dict[str, float]:
    traj = result.trajectory
    return {
        "tier1": float(np.sum(traj.shed1_kw) * dt_hours),
        "tier2": float(np.sum(traj.shed2_kw) * dt_hours),
        "tier3": float(np.sum(traj.shed3_kw) * dt_hours),
    }


def island_survival_hours(result: DispatchResult, dt_hours: float, *, tier1_tol_kw: float = 0.25) -> float:
    """Hours from the start of the island until tier-1 load is first shed."""
    shed = np.asarray(result.trajectory.shed1_kw, dtype=float)
    violated = np.where(shed > tier1_tol_kw)[0]
    if violated.size == 0:
        return float(shed.size * dt_hours)
    return float(violated[0] * dt_hours)


def comfort_violation_deg_steps(result: DispatchResult) -> float:
    traj = result.trajectory
    return float(np.sum(traj.comfort_lo_c + traj.comfort_hi_c))


def pct_savings(baseline: float, candidate: float) -> float:
    if abs(baseline) < 1e-9:
        return 0.0
    return 100.0 * (baseline - candidate) / abs(baseline)


def compare_controllers(
    problem: MicrogridProblem,
    mpc: DispatchResult,
    naive: DispatchResult,
    *,
    mpc_island: DispatchResult | None = None,
    naive_island: DispatchResult | None = None,
) -> ComparisonReport:
    dt = problem.dt_hours
    mpc_surv = island_survival_hours(mpc_island, dt) if mpc_island is not None else float("nan")
    naive_surv = island_survival_hours(naive_island, dt) if naive_island is not None else float("nan")
    mpc_t1 = unserved_kwh(mpc_island, dt)["tier1"] if mpc_island is not None else 0.0
    naive_t1 = unserved_kwh(naive_island, dt)["tier1"] if naive_island is not None else 0.0
    return ComparisonReport(
        scenario=problem.name,
        utility=problem.tariff.utility,
        mpc_cost_usd=mpc.costs.total_usd,
        naive_cost_usd=naive.costs.total_usd,
        cost_savings_pct=pct_savings(naive.costs.total_usd, mpc.costs.total_usd),
        mpc_peak_kw=mpc.peak_import_kw,
        naive_peak_kw=naive.peak_import_kw,
        peak_reduction_pct=pct_savings(naive.peak_import_kw, mpc.peak_import_kw),
        mpc_island_survival_h=mpc_surv,
        naive_island_survival_h=naive_surv,
        mpc_solve_time_s=mpc.solve_time_s,
        naive_solve_time_s=naive.solve_time_s,
        mpc_unserved_tier1_kwh=mpc_t1,
        naive_unserved_tier1_kwh=naive_t1,
    )


def with_island_copy(problem: MicrogridProblem) -> MicrogridProblem:
    return island_problem(problem)
