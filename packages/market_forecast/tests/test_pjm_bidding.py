"""PJM bid feasibility, battery reserve invariants, and benchmark economics."""

from __future__ import annotations

import numpy as np
import pytest

from market_forecast.pjm_bidding import (
    BatteryAsset,
    build_market_series,
    normalize_zone,
    run_benchmark,
    solve_bids,
    tariff_only_dispatch,
)


def test_zone_aliases():
    assert normalize_zone("pepco").zone == "PEPCO"
    assert normalize_zone("BGE").zone == "BGE"
    with pytest.raises(ValueError):
        normalize_zone("COMED")


def test_da_and_rt_lmp_positive(issued_forecast):
    series = build_market_series(issued_forecast.timestamps, "PEPCO", issued_forecast.load_kw.p90)
    assert np.all(series.da_lmp_usd_per_mwh > 0.0)
    assert np.all(series.rt_lmp_usd_per_mwh > 0.0)
    assert series.five_cp_mask.dtype == bool
    assert series.five_cp_mask.any()


def test_bge_market_series(issued_forecast):
    pepco = build_market_series(issued_forecast.timestamps, "PEPCO", issued_forecast.load_kw.p90)
    bge = build_market_series(issued_forecast.timestamps, "BGE", issued_forecast.load_kw.p90)
    assert pepco.da_lmp_usd_per_mwh.mean() != pytest.approx(bge.da_lmp_usd_per_mwh.mean())


def test_power_limit_honors_c_rate():
    battery = BatteryAsset(capacity_kwh=2000.0, power_kw=800.0, c_rate=0.25)
    assert battery.power_limit_kw == pytest.approx(500.0)


def test_market_bids_are_feasible(market_plan, battery):
    assert market_plan.feasible
    assert np.all(np.abs(market_plan.battery_kw) <= battery.power_limit_kw + 1e-6)
    assert np.all(market_plan.soc >= battery.reserve_soc - 1e-6)
    assert np.all(market_plan.soc <= battery.soc_max + 1e-6)
    assert np.all(market_plan.grid_import_kw >= -1e-9)
    assert np.all(market_plan.grid_export_kw >= -1e-9)
    both = (market_plan.grid_import_kw > 1e-6) & (market_plan.grid_export_kw > 1e-6)
    assert not np.any(both)


def test_baseline_respects_reserve(baseline_plan, battery):
    assert baseline_plan.feasible
    assert np.all(baseline_plan.soc >= battery.islanding_reserve - 1e-6)
    assert np.all(np.abs(baseline_plan.battery_kw) <= battery.power_limit_kw + 1e-6)


def test_islanding_reserve_floor_is_binding(issued_forecast):
    battery = BatteryAsset(soc=0.32, islanding_reserve=0.30, capacity_kwh=1800.0, c_rate=0.25, power_kw=450.0)
    plan = solve_bids(issued_forecast, zone="PEPCO", battery=battery)
    assert np.all(plan.soc >= 0.30 - 1e-6)
    # Starting near the floor, the first discharge cannot empty the reserve.
    assert plan.soc[0] >= 0.30 - 1e-6


def test_regd_offer_within_residual_inverter(market_plan, battery):
    residual_mw = (battery.power_limit_kw - np.abs(market_plan.battery_kw)) / 1000.0
    assert np.all(market_plan.regd_mw >= -1e-12)
    assert np.all(market_plan.regd_mw <= residual_mw + 1e-6)
    assert market_plan.regd_revenue_usd > 0.0


def test_da_rt_bids_sum_to_net_export(market_plan):
    scheduled = market_plan.grid_export_kw - market_plan.grid_import_kw
    reconstructed = market_plan.da_energy_bid_kw + market_plan.rt_energy_bid_kw
    assert np.allclose(scheduled, reconstructed, atol=1e-6)


def test_five_cp_peak_not_above_horizon_peak(market_plan):
    assert market_plan.five_cp_peak_kw <= market_plan.peak_import_kw + 1e-6
    assert market_plan.five_cp_cost_usd >= 0.0


def test_market_strategy_reduces_cost_versus_tariff_only(market_plan, baseline_plan):
    assert market_plan.net_cost_usd < baseline_plan.net_cost_usd
    assert market_plan.regd_revenue_usd > baseline_plan.regd_revenue_usd
    assert baseline_plan.regd_revenue_usd == 0.0


def test_benchmark_pepco_and_bge():
    pepco = run_benchmark("PEPCO", horizon_hours=48)
    bge = run_benchmark("BGE", horizon_hours=48)
    assert pepco.zone == "PEPCO"
    assert bge.zone == "BGE"
    assert pepco.market.feasible and pepco.baseline.feasible
    assert bge.market.feasible and bge.baseline.feasible
    assert pepco.cost_reduction_usd > 0.0
    assert bge.cost_reduction_usd > 0.0
    assert pepco.horizon_hours == 48


def test_soc_path_matches_power_sign(market_plan, battery):
    # Discharge (positive kW) cannot raise SoC; charge cannot lower it, ignoring clipping at bounds.
    soc = np.concatenate([[battery.soc], market_plan.soc])
    for i, p in enumerate(market_plan.battery_kw):
        if p > 1.0 and soc[i] > battery.reserve_soc + 0.01:
            assert market_plan.soc[i] <= soc[i] + 1e-9
        if p < -1.0 and soc[i] < battery.soc_max - 0.01:
            assert market_plan.soc[i] >= soc[i] - 1e-9
