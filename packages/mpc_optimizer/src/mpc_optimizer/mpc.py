"""Public MPC entry points: open-loop solve and receding-horizon loop."""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

from mpc_optimizer.solver import solve_linear_dispatch
from mpc_optimizer.types import DispatchResult, MicrogridProblem, ThermalParams


def solve_dispatch(problem: MicrogridProblem, *, time_limit_s: float = 2.0) -> DispatchResult:
    """Solve a 15-minute optimal dispatch over the problem horizon."""
    return solve_linear_dispatch(problem, time_limit_s=time_limit_s)


def _slice_problem(problem: MicrogridProblem, start: int, horizon: int, tz: float, tm: float, soc: float) -> MicrogridProblem:
    end = min(problem.n_steps, start + horizon)
    sl = slice(start, end)

    def cut(arr: np.ndarray) -> np.ndarray:
        return np.asarray(arr)[sl]

    thermal = ThermalParams(
        r_oa_k_per_kw=problem.thermal.r_oa_k_per_kw,
        r_zm_k_per_kw=problem.thermal.r_zm_k_per_kw,
        c_z_kwh_per_k=problem.thermal.c_z_kwh_per_k,
        c_m_kwh_per_k=problem.thermal.c_m_kwh_per_k,
        t_z0_c=tz,
        t_m0_c=tm,
        q_hvac_cool_cop=problem.thermal.q_hvac_cool_cop,
        q_hvac_heat_cop=problem.thermal.q_hvac_heat_cop,
    )
    battery = replace(problem.battery, soc_init=float(np.clip(soc, problem.battery.soc_min, problem.battery.soc_max)))
    remaining_frac = (end - start) / problem.n_steps
    flex = replace(
        problem.flex,
        ev_energy_kwh=problem.flex.ev_energy_kwh * remaining_frac,
        hp_energy_kwh=problem.flex.hp_energy_kwh * remaining_frac,
        ev_available=cut(problem.flex.ev_available),
        hp_available=cut(problem.flex.hp_available),
    )
    comfort = replace(
        problem.comfort,
        t_min_c=cut(problem.comfort.t_min_c),
        t_max_c=cut(problem.comfort.t_max_c),
        occupied=cut(problem.comfort.occupied),
    )
    loads = replace(
        problem.loads,
        tier1_kw=cut(problem.loads.tier1_kw),
        tier2_kw=cut(problem.loads.tier2_kw),
        tier3_kw=cut(problem.loads.tier3_kw),
    )
    forecast = replace(
        problem.forecast,
        outdoor_temp_c=cut(problem.forecast.outdoor_temp_c),
        pv_kw=cut(problem.forecast.pv_kw),
        internal_gain_kw=cut(problem.forecast.internal_gain_kw),
        solar_gain_kw=cut(problem.forecast.solar_gain_kw),
        cop_cool=cut(problem.forecast.cop_cool),
        cop_heat=cut(problem.forecast.cop_heat),
        hour_of_day=cut(problem.forecast.hour_of_day),
    )
    tariff = replace(
        problem.tariff,
        import_usd_per_kwh=cut(problem.tariff.import_usd_per_kwh),
        export_usd_per_kwh=cut(problem.tariff.export_usd_per_kwh),
        five_cp_mask=cut(problem.tariff.five_cp_mask),
    )
    return replace(
        problem,
        thermal=thermal,
        battery=battery,
        flex=flex,
        comfort=comfort,
        loads=loads,
        forecast=forecast,
        tariff=tariff,
        name=f"{problem.name}:rh[{start}:{end}]",
    )


@dataclass
class RecedingHorizonMPC:
    horizon_steps: int = 96
    apply_steps: int = 4
    time_limit_s: float = 2.0

    def solve_open_loop(self, problem: MicrogridProblem) -> DispatchResult:
        return solve_dispatch(problem, time_limit_s=self.time_limit_s)

    def run_closed_loop(self, problem: MicrogridProblem) -> DispatchResult:
        """Re-solve every `apply_steps` and stitch the applied controls."""
        n = problem.n_steps
        apply = max(1, self.apply_steps)
        tz = problem.thermal.t_z0_c
        tm = problem.thermal.t_m0_c
        soc = problem.battery.soc_init
        chunks: list[DispatchResult] = []
        t = 0
        total_solve = 0.0
        remaining_ev = problem.flex.ev_energy_kwh
        remaining_hp = problem.flex.hp_energy_kwh
        while t < n:
            window = min(self.horizon_steps, n - t)
            sub = _slice_problem(problem, t, window, tz, tm, soc)
            # Keep remaining flexible energy consistent with what is left to serve.
            sub = replace(
                sub,
                flex=replace(
                    sub.flex,
                    ev_energy_kwh=min(remaining_ev, float(np.sum(sub.flex.ev_available) * sub.flex.ev_p_max_kw * sub.dt_hours)),
                    hp_energy_kwh=min(remaining_hp, float(np.sum(sub.flex.hp_available) * sub.flex.hp_p_max_kw * sub.dt_hours)),
                ),
            )
            result = solve_dispatch(sub, time_limit_s=self.time_limit_s)
            if not result.success:
                return result
            total_solve += result.solve_time_s
            take = min(apply, result.n_steps)
            chunks.append(result)
            remaining_ev = max(0.0, remaining_ev - float(np.sum(result.trajectory.p_ev_kw[:take]) * problem.dt_hours))
            remaining_hp = max(0.0, remaining_hp - float(np.sum(result.trajectory.p_flex_hp_kw[:take]) * problem.dt_hours))
            tz = float(result.trajectory.tz_c[take])
            tm = float(result.trajectory.tm_c[take])
            soc = float(result.trajectory.soc[take])
            t += take

        return _stitch(problem, chunks, apply, total_solve)


def _stitch(problem: MicrogridProblem, chunks: list[DispatchResult], apply: int, total_solve: float) -> DispatchResult:
    from mpc_optimizer.solver import evaluate_costs

    n = problem.n_steps
    fields = [
        "p_imp_kw",
        "p_exp_kw",
        "p_ch_kw",
        "p_dis_kw",
        "p_cool_kw",
        "p_heat_kw",
        "p_ev_kw",
        "p_flex_hp_kw",
        "p_chp_kw",
        "q_chp_kw",
        "p_curt_kw",
        "shed1_kw",
        "shed2_kw",
        "shed3_kw",
        "comfort_lo_c",
        "comfort_hi_c",
    ]
    stacked = {name: [] for name in fields}
    tz = [problem.thermal.t_z0_c]
    tm = [problem.thermal.t_m0_c]
    soc = [problem.battery.soc_init]
    remaining = n
    for chunk in chunks:
        take = min(apply, remaining, chunk.n_steps)
        traj = chunk.trajectory
        for name in fields:
            stacked[name].append(np.asarray(getattr(traj, name))[:take])
        tz.extend(np.asarray(traj.tz_c)[1 : take + 1].tolist())
        tm.extend(np.asarray(traj.tm_c)[1 : take + 1].tolist())
        soc.extend(np.asarray(traj.soc)[1 : take + 1].tolist())
        remaining -= take
    from mpc_optimizer.types import DispatchTrajectory

    traj = DispatchTrajectory(
        **{name: np.concatenate(stacked[name]) for name in fields},
        tz_c=np.asarray(tz, dtype=float),
        tm_c=np.asarray(tm, dtype=float),
        soc=np.asarray(soc, dtype=float),
    )
    peak = float(np.max(traj.p_imp_kw)) if problem.mode == "grid" else 0.0
    costs = evaluate_costs(problem, traj, peak)
    return DispatchResult(
        status="optimal",
        success=True,
        objective_usd=costs.total_usd,
        solve_time_s=total_solve,
        peak_import_kw=peak,
        trajectory=traj,
        costs=costs,
        message="receding-horizon stitch",
        n_steps=n,
        dt_hours=problem.dt_hours,
        mode=problem.mode,
        extras={"apply_steps": apply, "n_resolves": len(chunks)},
    )
