"""Monte Carlo resilience stress tests for the Maryland feeder twin."""

from __future__ import annotations

from typing import Any

import numpy as np

from feeder_twin.islanding import evaluate_island
from feeder_twin.loads import day_ahead_snapshots, snapshot_loads
from feeder_twin.metrics import improvement_pct, reliability_metrics
from feeder_twin.network import FeederNetwork, build_maryland_feeder
from feeder_twin.powerflow import solve_distflow
from feeder_twin.thermal import TransformerThermalModel
from feeder_twin.types import MonteCarloReport, NodeKind, Season
from feeder_twin.weather import apply_cloud_transient, generate_weather


def _customer_count(network: FeederNetwork, bus_ids: list[int]) -> int:
    return sum(network.buses[i].customers for i in bus_ids)


def run_monte_carlo(
    trials: int = 24,
    hours: int = 24,
    seed: int = 42,
    season: Season | str = Season.SUMMER_HEATWAVE,
    network: FeederNetwork | None = None,
) -> MonteCarloReport:
    if trials <= 0 or hours <= 0:
        raise ValueError("trials and hours must be positive")
    net = network or build_maryland_feeder()
    rng = np.random.default_rng(seed)
    season_key = Season(season).value
    customers = net.customer_buses()
    total_customers = float(sum(b.customers for b in customers))
    critical = [b for b in net.buses if b.is_critical]
    building = next(b for b in net.buses if b.kind is NodeKind.SMART_BUILDING)
    lateral_ids = [br.idx for br in net.branches if br.name.startswith("east-") or br.name.startswith("west-") or br.name.startswith("head-")]

    base_ci = base_cm = base_viol = base_obs = base_uns = base_crit_up = 0.0
    twin_ci = twin_cm = twin_viol = twin_obs = twin_uns = twin_crit_up = 0.0
    crit_hours = 0.0
    records: list[dict[str, Any]] = []

    for trial in range(trials):
        trial_seed = int(rng.integers(0, 2**31 - 1))
        weather = generate_weather(season_key, hours=hours, seed=trial_seed)
        cloud_lo = min(10, max(hours - 1, 0))
        cloud_hi = min(16, hours)
        if cloud_hi <= cloud_lo:
            cloud_hour = min(hours - 1, max(hours // 2, 0))
        else:
            cloud_hour = int(rng.integers(cloud_lo, cloud_hi))
        if rng.random() < 0.55:
            weather = apply_cloud_transient(weather, cloud_hour, depth=float(rng.uniform(0.35, 0.85)))
        snaps = day_ahead_snapshots(net, weather, islanded=False)

        utility_outage = rng.random() < 0.28
        outage_start = int(rng.integers(0, hours))
        outage_len = int(rng.integers(1, 5))
        fault_branch = int(rng.choice(lateral_ids)) if rng.random() < 0.40 else None
        fault_start = int(rng.integers(0, hours))
        fault_len = int(rng.integers(1, 4))

        thermal = TransformerThermalModel(rating_kva=building.transformer_kva)
        thermal.reset(weather[0].temp_c, 0.4)

        trial_base_uns = trial_twin_uns = 0.0
        trial_base_viol = trial_twin_viol = 0
        trial_base_out_customers = trial_twin_out_customers = 0
        base_interrupted = False
        twin_interrupted = False

        for h in range(hours):
            snap = snaps[h]
            loaded = net.with_injections(snap.p_kw, snap.q_kvar)
            open_ids: set[int] = set()
            in_outage = utility_outage and outage_start <= h < outage_start + outage_len
            in_fault = fault_branch is not None and fault_start <= h < fault_start + fault_len
            if in_fault:
                open_ids.add(fault_branch)
            if in_outage:
                head = next(br.idx for br in net.branches if br.name == "sub-head")
                open_ids.add(head)
            faulted = loaded.with_open_branches(open_ids)
            pf = solve_distflow(faulted)
            live = {b.bus_id for b in pf.buses if b.energized and b.v_pu > 0.5}
            dark_customers = [b.idx for b in customers if b.idx not in live]
            n_dark = _customer_count(net, dark_customers)
            if n_dark:
                base_interrupted = True
                trial_base_out_customers = max(trial_base_out_customers, n_dark)
                base_cm += 60.0 * n_dark
            uns = sum(max(snap.p_kw[i], 0.0) for i in dark_customers)
            trial_base_uns += uns
            base_uns += uns
            viol = sum(1 for b in pf.buses if b.energized and b.ansi_violation)
            trial_base_viol += viol
            base_viol += viol
            base_obs += max(len(live), 1)
            for c in critical:
                crit_hours += 1.0
                if c.idx in live and pf.bus_voltage(c.idx) >= 0.95:
                    base_crit_up += 1.0

            # Twin: island when the utility is gone; otherwise ride through with DistFlow.
            if in_outage:
                island_snap = snapshot_loads(net, weather[h], building_battery_kw=0.0)
                island = evaluate_island(
                    net.with_injections(island_snap.p_kw, island_snap.q_kvar),
                    island_snap,
                    available_kw=building.battery_kw,
                )
                served = set(island.served_buses)
                dark_t = [b.idx for b in customers if b.idx not in served]
                n_dark_t = _customer_count(net, dark_t)
                if n_dark_t:
                    twin_interrupted = True
                    trial_twin_out_customers = max(trial_twin_out_customers, n_dark_t)
                    twin_cm += 60.0 * n_dark_t
                uns_t = sum(max(island_snap.p_kw[i], 0.0) for i in dark_t)
                trial_twin_uns += uns_t
                twin_uns += uns_t
                twin_obs += max(len(served), 1)
                if island.min_v_pu < 0.95 or island.min_v_pu > 1.05:
                    twin_viol += len(served)
                    trial_twin_viol += len(served)
                for c in critical:
                    if c.idx in served:
                        twin_crit_up += 1.0
            else:
                twin_pf = pf
                live_t = live
                dark_t = dark_customers
                n_dark_t = n_dark
                if n_dark_t:
                    twin_interrupted = True
                    trial_twin_out_customers = max(trial_twin_out_customers, n_dark_t)
                    twin_cm += 60.0 * n_dark_t
                uns_t = uns
                trial_twin_uns += uns_t
                twin_uns += uns_t
                viol_t = viol
                trial_twin_viol += viol_t
                twin_viol += viol_t
                twin_obs += max(len(live_t), 1)
                for c in critical:
                    if c.idx in live_t and twin_pf.bus_voltage(c.idx) >= 0.95:
                        twin_crit_up += 1.0

            kva = abs(snap.p_kw[building.idx]) + 0.15 * building.transformer_kva
            thermal.step(1.0, kva, weather[h].temp_c)

        if base_interrupted:
            base_ci += trial_base_out_customers
        if twin_interrupted:
            twin_ci += trial_twin_out_customers

        records.append(
            {
                "trial": trial,
                "seed": trial_seed,
                "utility_outage": bool(utility_outage),
                "fault_branch": fault_branch,
                "baseline_unserved_kwh": round(trial_base_uns, 6),
                "twin_unserved_kwh": round(trial_twin_uns, 6),
                "baseline_voltage_violations": trial_base_viol,
                "twin_voltage_violations": trial_twin_viol,
                "building_hot_spot_c": round(thermal.hot_spot_c, 4),
            }
        )

    baseline = reliability_metrics(
        base_ci, base_cm, total_customers * trials, base_viol, base_obs, base_uns, base_crit_up, crit_hours
    )
    twin = reliability_metrics(
        twin_ci, twin_cm, total_customers * trials, twin_viol, twin_obs, twin_uns, twin_crit_up, crit_hours
    )
    return MonteCarloReport(
        seed=seed,
        trials=trials,
        season=season_key,
        hours=hours,
        baseline=baseline,
        twin=twin,
        saidi_improvement_pct=improvement_pct(baseline.saidi_minutes, twin.saidi_minutes),
        saifi_improvement_pct=improvement_pct(baseline.saifi, twin.saifi),
        trial_records=records,
    )
