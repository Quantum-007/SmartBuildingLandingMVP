"""Rule-based baseline dispatcher used for MPC savings comparisons."""

from __future__ import annotations

import time

import numpy as np

from mpc_optimizer.battery import rollout_soc, soc_step
from mpc_optimizer.solver import evaluate_costs
from mpc_optimizer.thermal import discretize_2r2c, hvac_thermal_kw
from mpc_optimizer.types import DispatchResult, DispatchTrajectory, MicrogridProblem


def _clip(value: float, lo: float, hi: float) -> float:
    return float(min(max(value, lo), hi))


def simulate_naive(problem: MicrogridProblem) -> DispatchResult:
    t0 = time.perf_counter()
    n = problem.n_steps
    dt = problem.dt_hours
    model = discretize_2r2c(problem.thermal, dt)
    island = problem.mode == "island"
    batt = problem.battery

    p_imp = np.zeros(n)
    p_exp = np.zeros(n)
    p_ch = np.zeros(n)
    p_dis = np.zeros(n)
    p_cool = np.zeros(n)
    p_heat = np.zeros(n)
    p_ev = np.zeros(n)
    p_flex = np.zeros(n)
    p_chp = np.zeros(n)
    q_chp = np.zeros(n)
    p_curt = np.zeros(n)
    shed1 = np.zeros(n)
    shed2 = np.zeros(n)
    shed3 = np.zeros(n)
    s_lo = np.zeros(n)
    s_hi = np.zeros(n)
    tz = np.zeros(n + 1)
    tm = np.zeros(n + 1)
    soc = np.zeros(n + 1)
    tz[0] = problem.thermal.t_z0_c
    tm[0] = problem.thermal.t_m0_c
    soc[0] = batt.soc_init

    ev_remaining = problem.flex.ev_energy_kwh
    hp_remaining = problem.flex.hp_energy_kwh
    prices = problem.tariff.effective_import_usd_per_kwh
    peak_price = float(np.max(prices)) if prices.size else 0.0
    cheap_price = float(np.min(prices)) if prices.size else 0.0
    price_span = max(peak_price - cheap_price, 1e-6)

    for t in range(n):
        tmin = float(problem.comfort.t_min_c[t])
        tmax = float(problem.comfort.t_max_c[t])
        occupied = bool(problem.comfort.occupied[t])
        # Naive holds a mid-band setpoint and does not pre-condition.
        if occupied:
            heat_set = tmin + 0.35
            cool_set = tmax - 0.35
        else:
            heat_set = tmin + 0.15
            cool_set = tmax - 0.15

        q_dist = float(problem.forecast.internal_gain_kw[t] + problem.forecast.solar_gain_kw[t])
        t_out = float(problem.forecast.outdoor_temp_c[t])
        cop_c = float(problem.forecast.cop_cool[t])
        cop_h = float(problem.forecast.cop_heat[t])

        # One-step inverse to hit the naive setpoint if capacity allows.
        tz_free_next = model.ad[0, 0] * tz[t] + model.ad[0, 1] * tm[t] + model.bd_q[0] * q_dist + model.ed_out[0] * t_out
        q_needed = 0.0
        if tz_free_next > cool_set:
            q_needed = (cool_set - tz_free_next) / model.bd_q[0]
        elif tz_free_next < heat_set:
            q_needed = (heat_set - tz_free_next) / model.bd_q[0]

        # Winter CHP: run to follow heating and expensive hours; island: keep available.
        heat_needed_kw = max(q_needed, 0.0)
        hour = float(problem.forecast.hour_of_day[t])
        expensive = prices[t] >= cheap_price + 0.55 * price_span
        if island:
            p_chp[t] = problem.chp.p_max_kw if (heat_needed_kw > 5.0 or expensive or t_out < 5.0) else 0.45 * problem.chp.p_max_kw
        elif heat_needed_kw > 8.0 and problem.chp.fuel_usd_per_kwh_e < prices[t] + 0.02:
            p_chp[t] = min(problem.chp.p_max_kw, max(problem.chp.p_min_kw, heat_needed_kw / max(problem.chp.heat_to_power_ratio, 1e-6)))
        else:
            p_chp[t] = 0.0
        q_chp[t] = min(problem.chp.heat_to_power_ratio * p_chp[t], max(heat_needed_kw, 0.0))

        q_hvac_target = q_needed - q_chp[t]
        if q_hvac_target >= 0:
            p_heat[t] = _clip(q_hvac_target / cop_h, 0.0, problem.hvac.p_heat_max_kw)
            p_cool[t] = 0.0
        else:
            p_cool[t] = _clip((-q_hvac_target) / cop_c, 0.0, problem.hvac.p_cool_max_kw)
            p_heat[t] = 0.0

        if problem.flex.ev_available[t] and ev_remaining > 1e-9:
            remaining_slots = int(np.sum(problem.flex.ev_available[t:]))
            must_charge_now = ev_remaining > (remaining_slots - 1) * problem.flex.ev_p_max_kw * dt + 1e-9
            overnight = hour >= 21.0 or hour < 6.0
            if overnight or must_charge_now:
                p_ev[t] = min(problem.flex.ev_p_max_kw, ev_remaining / dt)
                ev_remaining -= p_ev[t] * dt
        if problem.flex.hp_available[t] and hp_remaining > 1e-9:
            # Naive runs DHW in the first available window of the morning/evening.
            if island:
                p_flex[t] = 0.0
            elif 5.0 <= hour < 8.0 or 18.0 <= hour < 21.0 or hp_remaining > 0.6 * problem.flex.hp_energy_kwh:
                p_flex[t] = min(problem.flex.hp_p_max_kw, hp_remaining / dt)
                hp_remaining -= p_flex[t] * dt

        base = float(problem.loads.total_kw[t])
        pv = float(problem.forecast.pv_kw[t])
        load = base + p_cool[t] + p_heat[t] + p_ev[t] + p_flex[t]
        net = load - pv - p_chp[t]  # positive => deficit

        soc_floor = batt.soc_min if island else batt.soc_reserve
        if net < 0:
            charge_room_kw = max((batt.soc_max - soc[t]) * batt.capacity_kwh / (batt.eta_charge * dt), 0.0)
            p_ch[t] = min(-net, batt.p_charge_limit_kw, charge_room_kw)
            leftover = -net - p_ch[t]
            if island:
                p_curt[t] = leftover
            else:
                p_exp[t] = leftover
        else:
            # A typical operator peak-shaves loosely, not all the way to the billed ratchet.
            target_import = 0.0 if island else max(problem.tariff.ratchet_kw * 1.18, problem.tariff.ratchet_kw + 25.0)
            if island or expensive:
                discharge_need = net
            elif net > target_import:
                discharge_need = net - target_import
            else:
                discharge_need = 0.0
            if discharge_need > 0.0:
                energy_avail = max((soc[t] - soc_floor) * batt.capacity_kwh * batt.eta_discharge / dt, 0.0)
                p_dis[t] = min(discharge_need, batt.p_discharge_limit_kw, energy_avail)
            residual = net - p_dis[t]
            if residual > 1e-9:
                if island:
                    shed3[t] = min(residual, float(problem.loads.tier3_kw[t]))
                    residual -= shed3[t]
                    shed2[t] = min(residual, float(problem.loads.tier2_kw[t]))
                    residual -= shed2[t]
                    shed1[t] = min(residual, float(problem.loads.tier1_kw[t]))
                    residual -= shed1[t]
                    # Last resort: drop flexible EV/HP already partly handled; curtail negative residual unused.
                    if residual > 1e-6:
                        # Reduce HVAC if still short, accepting comfort slack.
                        cut = min(residual, p_cool[t] + p_heat[t])
                        if p_cool[t] >= p_heat[t]:
                            p_cool[t] -= min(cut, p_cool[t])
                        else:
                            p_heat[t] -= min(cut, p_heat[t])
                else:
                    p_imp[t] = residual

        q_th = q_dist + hvac_thermal_kw(p_cool[t], p_heat[t], q_chp[t], cop_c, cop_h)
        tz[t + 1], tm[t + 1] = model.step(tz[t], tm[t], q_th, t_out)
        soc[t + 1] = soc_step(soc[t], p_ch[t], p_dis[t], batt, dt)
        s_lo[t] = max(tmin - tz[t + 1], 0.0)
        s_hi[t] = max(tz[t + 1] - tmax, 0.0)

    # If EV/HP energy was not fully delivered, the comparison still records the shortfall in extras.
    traj = DispatchTrajectory(
        p_imp_kw=p_imp,
        p_exp_kw=p_exp,
        p_ch_kw=p_ch,
        p_dis_kw=p_dis,
        p_cool_kw=p_cool,
        p_heat_kw=p_heat,
        p_ev_kw=p_ev,
        p_flex_hp_kw=p_flex,
        p_chp_kw=p_chp,
        q_chp_kw=q_chp,
        p_curt_kw=p_curt,
        shed1_kw=shed1,
        shed2_kw=shed2,
        shed3_kw=shed3,
        tz_c=tz,
        tm_c=tm,
        soc=soc,
        comfort_lo_c=s_lo,
        comfort_hi_c=s_hi,
    )
    # Numerical hygiene on SoC replay.
    traj.soc = rollout_soc(batt.soc_init, p_ch, p_dis, batt, dt)
    peak = float(np.max(p_imp)) if not island else 0.0
    costs = evaluate_costs(problem, traj, peak)
    elapsed = time.perf_counter() - t0
    return DispatchResult(
        status="heuristic",
        success=True,
        objective_usd=costs.total_usd,
        solve_time_s=elapsed,
        peak_import_kw=peak,
        trajectory=traj,
        costs=costs,
        message="rule-based baseline",
        solver="naive",
        n_steps=n,
        dt_hours=dt,
        mode=problem.mode,
        extras={
            "ev_energy_kwh": float(np.sum(p_ev) * dt),
            "hp_energy_kwh": float(np.sum(p_flex) * dt),
            "ev_shortfall_kwh": max(ev_remaining, 0.0),
            "hp_shortfall_kwh": max(hp_remaining, 0.0),
            "soc_final": float(traj.soc[-1]),
        },
    )
