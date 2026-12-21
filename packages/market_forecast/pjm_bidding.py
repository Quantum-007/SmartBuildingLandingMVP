"""PJM PEPCO / BGE wholesale bidding, RegD mileage, and 5CP capacity-tag control.

The engine builds risk-aware 15-minute bids from the probabilistic net-load
forecast. Battery state of charge, C-rate, cycle degradation, and a
neighborhood islanding reserve floor are hard constraints. A tariff-only
self-consumption strategy is the cost baseline.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from math import exp
from typing import Literal

import numpy as np

from market_forecast.forecaster import (
    MARYLAND_TZ,
    STEPS_PER_HOUR,
    ForecastResult,
    SiteConfig,
    _as_local,
    evaluate_forecast,
    fifteen_minute_index,
    forecast,
)

ZoneName = Literal["PEPCO", "BGE"]
STEP_HOURS = 1.0 / STEPS_PER_HOUR

# Representative PJM planning prices, not live market data.
REGD_CAPABILITY_USD_PER_MW_H = 24.50
REGD_MILEAGE_USD_PER_DELTA_MW = 0.92
REGD_MILEAGE_RATIO = 3.15
REGD_PERFORMANCE_SCORE = 0.93
FIVE_CP_SHADOW_USD_PER_KWH = 1.28
CAPACITY_USD_PER_KW_YEAR = 92.0


@dataclass(frozen=True)
class ZoneMarket:
    zone: ZoneName
    display_name: str
    da_offpeak_usd_per_mwh: float
    da_peak_usd_per_mwh: float
    rt_vol_usd_per_mwh: float
    retail_offpeak_usd_per_kwh: float
    retail_peak_usd_per_kwh: float
    retail_shoulder_usd_per_kwh: float
    export_credit_fraction: float
    demand_usd_per_kw_month: float


PEPCO = ZoneMarket(
    zone="PEPCO",
    display_name="PJM PEPCO zone / Pepco Maryland",
    da_offpeak_usd_per_mwh=29.5,
    da_peak_usd_per_mwh=68.0,
    rt_vol_usd_per_mwh=11.5,
    retail_offpeak_usd_per_kwh=0.078,
    retail_peak_usd_per_kwh=0.186,
    retail_shoulder_usd_per_kwh=0.121,
    export_credit_fraction=0.92,
    demand_usd_per_kw_month=16.40,
)

BGE = ZoneMarket(
    zone="BGE",
    display_name="PJM BGE zone / Baltimore Gas and Electric",
    da_offpeak_usd_per_mwh=28.0,
    da_peak_usd_per_mwh=71.5,
    rt_vol_usd_per_mwh=12.0,
    retail_offpeak_usd_per_kwh=0.081,
    retail_peak_usd_per_kwh=0.194,
    retail_shoulder_usd_per_kwh=0.128,
    export_credit_fraction=0.90,
    demand_usd_per_kw_month=14.85,
)

ZONES: dict[str, ZoneMarket] = {"PEPCO": PEPCO, "BGE": BGE}


@dataclass
class BatteryAsset:
    capacity_kwh: float = 1800.0
    power_kw: float = 450.0
    c_rate: float = 0.25
    soc: float = 0.58
    soc_min: float = 0.10
    soc_max: float = 0.90
    islanding_reserve: float = 0.30
    eta_charge: float = 0.95
    eta_discharge: float = 0.95
    degradation_usd_per_kwh: float = 0.042

    @property
    def power_limit_kw(self) -> float:
        return min(self.power_kw, self.c_rate * self.capacity_kwh)

    @property
    def reserve_soc(self) -> float:
        return max(self.soc_min, self.islanding_reserve)

    @property
    def usable_kwh(self) -> float:
        return self.capacity_kwh * (self.soc_max - self.reserve_soc)


@dataclass
class MarketSeries:
    timestamps: list[datetime]
    da_lmp_usd_per_mwh: np.ndarray
    rt_lmp_usd_per_mwh: np.ndarray
    retail_usd_per_kwh: np.ndarray
    five_cp_mask: np.ndarray
    regd_capability_usd_per_mw_h: np.ndarray

    @property
    def da_usd_per_kwh(self) -> np.ndarray:
        return self.da_lmp_usd_per_mwh / 1000.0

    @property
    def rt_usd_per_kwh(self) -> np.ndarray:
        return self.rt_lmp_usd_per_mwh / 1000.0


@dataclass
class BidPlan:
    timestamps: list[datetime]
    zone: str
    battery_kw: np.ndarray
    soc: np.ndarray
    grid_import_kw: np.ndarray
    grid_export_kw: np.ndarray
    da_energy_bid_kw: np.ndarray
    rt_energy_bid_kw: np.ndarray
    regd_mw: np.ndarray
    five_cp_import_kw: np.ndarray
    energy_cost_usd: float
    export_revenue_usd: float
    da_rt_arbitrage_usd: float
    regd_revenue_usd: float
    five_cp_cost_usd: float
    degradation_usd: float
    demand_cost_usd: float
    net_cost_usd: float
    peak_import_kw: float
    five_cp_peak_kw: float
    feasible: bool
    notes: str = ""

    def as_dict(self) -> dict[str, float | str | bool]:
        return {
            "zone": self.zone,
            "energy_cost_usd": self.energy_cost_usd,
            "export_revenue_usd": self.export_revenue_usd,
            "da_rt_arbitrage_usd": self.da_rt_arbitrage_usd,
            "regd_revenue_usd": self.regd_revenue_usd,
            "five_cp_cost_usd": self.five_cp_cost_usd,
            "degradation_usd": self.degradation_usd,
            "demand_cost_usd": self.demand_cost_usd,
            "net_cost_usd": self.net_cost_usd,
            "peak_import_kw": self.peak_import_kw,
            "five_cp_peak_kw": self.five_cp_peak_kw,
            "feasible": self.feasible,
            "notes": self.notes,
        }


@dataclass
class BenchmarkReport:
    zone: str
    horizon_hours: int
    market: BidPlan
    baseline: BidPlan
    cost_reduction_usd: float
    cost_reduction_pct: float
    revenue_uplift_usd: float
    forecast_mae_net_kw: float
    extras: dict[str, float] = field(default_factory=dict)

    def as_dict(self) -> dict:
        return {
            "zone": self.zone,
            "horizon_hours": self.horizon_hours,
            "market": self.market.as_dict(),
            "baseline": self.baseline.as_dict(),
            "cost_reduction_usd": self.cost_reduction_usd,
            "cost_reduction_pct": self.cost_reduction_pct,
            "revenue_uplift_usd": self.revenue_uplift_usd,
            "forecast_mae_net_kw": self.forecast_mae_net_kw,
            "extras": self.extras,
        }


def normalize_zone(zone: str) -> ZoneMarket:
    key = zone.strip().upper().replace(" ", "").replace("-", "")
    aliases = {
        "PEPCO": "PEPCO",
        "PEP": "PEPCO",
        "PEPCOM D": "PEPCO",
        "PEPCOMD": "PEPCO",
        "BGE": "BGE",
        "BG&E": "BGE",
    }
    if key not in aliases:
        raise ValueError(f"unknown PJM zone '{zone}', expected PEPCO or BGE")
    return ZONES[aliases[key]]


def _hour(ts: datetime) -> float:
    local = _as_local(ts)
    return local.hour + local.minute / 60.0


def retail_tou_rate(market: ZoneMarket, ts: datetime) -> float:
    local = _as_local(ts)
    hour = _hour(local)
    weekday = local.weekday() < 5
    summer = local.month in (6, 7, 8, 9)
    if not weekday:
        return market.retail_offpeak_usd_per_kwh
    if summer:
        if 12.0 <= hour < 20.0:
            return market.retail_peak_usd_per_kwh
        if 10.0 <= hour < 12.0 or 20.0 <= hour < 22.0:
            return market.retail_shoulder_usd_per_kwh
        return market.retail_offpeak_usd_per_kwh
    if 6.0 <= hour < 10.0 or 17.0 <= hour < 21.0:
        return market.retail_peak_usd_per_kwh * 0.86
    return market.retail_offpeak_usd_per_kwh


def day_ahead_lmp(market: ZoneMarket, ts: datetime) -> float:
    local = _as_local(ts)
    hour = _hour(local)
    weekend = 0.86 if local.weekday() >= 5 else 1.0
    summer = 1.12 if local.month in (6, 7, 8) else 1.0
    morning = 9.5 * exp(-0.5 * ((hour - 8.0) / 1.7) ** 2)
    evening = (market.da_peak_usd_per_mwh - market.da_offpeak_usd_per_mwh) * exp(
        -0.5 * ((hour - 17.2) / 2.4) ** 2
    )
    midday_solar_dip = -6.5 * exp(-0.5 * ((hour - 13.0) / 2.0) ** 2) if local.month in (4, 5, 6, 7, 8, 9) else 0.0
    return max(12.0, (market.da_offpeak_usd_per_mwh + morning + evening + midday_solar_dip) * weekend * summer)


def real_time_lmp(market: ZoneMarket, ts: datetime, da: float) -> float:
    local = _as_local(ts)
    hour = _hour(local)
    # Deterministic RT deviation: afternoon scarcity spikes, overnight softness.
    scarcity = market.rt_vol_usd_per_mwh * exp(-0.5 * ((hour - 16.6) / 1.5) ** 2)
    overnight = -0.35 * market.rt_vol_usd_per_mwh * exp(-0.5 * ((hour - 3.0) / 2.2) ** 2)
    wiggle = 2.4 * np.sin(hour * 1.7 + (0.4 if market.zone == "BGE" else 0.0))
    return max(8.0, da + scarcity + overnight + float(wiggle))


def five_cp_mask_for(timestamps: list[datetime], load_p90: np.ndarray) -> np.ndarray:
    """Flag likely PJM 5CP hours: summer weekday afternoons, 15:00-18:00 local."""
    mask = np.zeros(len(timestamps), dtype=bool)
    _ = load_p90  # retained for call-site compatibility; window is clock-based
    for i, ts in enumerate(timestamps):
        local = _as_local(ts)
        hour = _hour(local)
        if local.month in (6, 7, 8) and local.weekday() < 5 and 15.0 <= hour < 18.0:
            mask[i] = True
    return mask


def build_market_series(
    timestamps: list[datetime],
    zone: str,
    load_p90: np.ndarray | None = None,
) -> MarketSeries:
    market = normalize_zone(zone)
    da = np.array([day_ahead_lmp(market, ts) for ts in timestamps], dtype=float)
    rt = np.array([real_time_lmp(market, ts, float(p)) for ts, p in zip(timestamps, da)], dtype=float)
    retail = np.array([retail_tou_rate(market, ts) for ts in timestamps], dtype=float)
    p90 = np.asarray(load_p90 if load_p90 is not None else np.ones(len(timestamps)), dtype=float)
    mask = five_cp_mask_for(timestamps, p90)
    cap = np.full(len(timestamps), REGD_CAPABILITY_USD_PER_MW_H, dtype=float)
    # Regulation prices firm up during evening ramps.
    for i, ts in enumerate(timestamps):
        hour = _hour(ts)
        cap[i] *= 1.0 + 0.18 * exp(-0.5 * ((hour - 18.0) / 2.0) ** 2)
    return MarketSeries(timestamps, da, rt, retail, mask, cap)


def _clip_battery_power(
    desired_kw: float,
    soc: float,
    battery: BatteryAsset,
    dt_h: float,
) -> float:
    """Positive = discharge, negative = charge. Enforces C-rate, power, SoC, reserve."""
    p_lim = battery.power_limit_kw
    desired = float(np.clip(desired_kw, -p_lim, p_lim))
    if desired >= 0.0:
        max_discharge_kw = max(0.0, (soc - battery.reserve_soc) * battery.capacity_kwh * battery.eta_discharge / dt_h)
        return min(desired, max_discharge_kw, p_lim)
    max_charge_kw = max(0.0, (battery.soc_max - soc) * battery.capacity_kwh / (battery.eta_charge * dt_h))
    return -min(-desired, max_charge_kw, p_lim)


def _apply_soc(soc: float, battery_kw: float, battery: BatteryAsset, dt_h: float) -> float:
    if battery_kw >= 0.0:
        delta = -(battery_kw * dt_h) / (battery.eta_discharge * battery.capacity_kwh)
    else:
        delta = (-battery_kw * dt_h) * battery.eta_charge / battery.capacity_kwh
    new_soc = soc + delta
    return float(np.clip(new_soc, battery.reserve_soc, battery.soc_max))


def _settle_interval(
    net_load_kw: float,
    battery_kw: float,
    retail: float,
    export_price: float,
    dt_h: float,
) -> tuple[float, float, float, float]:
    """Return import_kw, export_kw, energy_cost, export_revenue for one step."""
    residual = net_load_kw - battery_kw
    if residual >= 0.0:
        import_kw = residual
        export_kw = 0.0
        cost = import_kw * retail * dt_h
        revenue = 0.0
    else:
        import_kw = 0.0
        export_kw = -residual
        cost = 0.0
        revenue = export_kw * export_price * dt_h
    return import_kw, export_kw, cost, revenue


def _regd_mileage_revenue(regd_mw: float, capability_price: float, dt_h: float) -> float:
    capability = regd_mw * capability_price * dt_h
    mileage = regd_mw * REGD_MILEAGE_RATIO * REGD_PERFORMANCE_SCORE * REGD_MILEAGE_USD_PER_DELTA_MW * dt_h
    return capability + mileage


def _plan_from_trajectory(
    *,
    timestamps: list[datetime],
    zone: str,
    battery_kw: np.ndarray,
    soc: np.ndarray,
    import_kw: np.ndarray,
    export_kw: np.ndarray,
    da_bid: np.ndarray,
    rt_bid: np.ndarray,
    regd_mw: np.ndarray,
    market: MarketSeries,
    zone_market: ZoneMarket,
    battery: BatteryAsset,
    notes: str,
) -> BidPlan:
    dt = STEP_HOURS
    energy_cost = float(np.sum(import_kw * market.retail_usd_per_kwh) * dt)
    export_price = np.where(
        da_bid != 0.0,
        market.da_usd_per_kwh,
        zone_market.export_credit_fraction * market.retail_usd_per_kwh,
    )
    # Baseline uses net-metering credit; market strategy can settle exports at DA LMP.
    if notes.startswith("tariff"):
        export_price = zone_market.export_credit_fraction * market.retail_usd_per_kwh
        export_revenue = float(np.sum(export_kw * export_price) * dt)
        da_rt = 0.0
        regd_rev = 0.0
    else:
        export_revenue = float(np.sum(export_kw * market.da_usd_per_kwh) * dt)
        # DA vs RT: scheduled DA energy versus residual RT imbalance.
        imbalance_kw = (export_kw - import_kw) - da_bid
        da_settle = float(np.sum(da_bid * market.da_usd_per_kwh) * dt)
        rt_settle = float(np.sum(imbalance_kw * market.rt_usd_per_kwh) * dt)
        # Incremental DA/RT value relative to settling the same flow at DA only.
        da_rt = da_settle + rt_settle - float(np.sum((export_kw - import_kw) * market.da_usd_per_kwh) * dt)
        export_revenue = float(np.sum(export_kw * market.da_usd_per_kwh) * dt)
        regd_rev = float(
            sum(
                _regd_mileage_revenue(float(r), float(c), dt)
                for r, c in zip(regd_mw, market.regd_capability_usd_per_mw_h)
            )
        )
    throughput = float(np.sum(np.abs(battery_kw)) * dt)
    degradation = throughput * battery.degradation_usd_per_kwh
    peak = float(np.max(import_kw)) if import_kw.size else 0.0
    demand_cost = peak * zone_market.demand_usd_per_kw_month * (len(timestamps) / (30.0 * STEPS_PER_HOUR * 24.0))
    five_cp_peak = float(np.max(import_kw[market.five_cp_mask])) if np.any(market.five_cp_mask) else 0.0
    five_cp_cost = five_cp_peak * CAPACITY_USD_PER_KW_YEAR * (len(timestamps) / 8760.0)
    five_cp_cost += float(np.sum(import_kw[market.five_cp_mask]) * FIVE_CP_SHADOW_USD_PER_KWH * dt) * 0.15
    net = energy_cost + demand_cost + five_cp_cost + degradation - export_revenue - da_rt - regd_rev
    feasible = _trajectory_feasible(soc, battery_kw, battery)
    return BidPlan(
        timestamps=timestamps,
        zone=zone_market.zone,
        battery_kw=battery_kw,
        soc=soc,
        grid_import_kw=import_kw,
        grid_export_kw=export_kw,
        da_energy_bid_kw=da_bid,
        rt_energy_bid_kw=rt_bid,
        regd_mw=regd_mw,
        five_cp_import_kw=np.where(market.five_cp_mask, import_kw, 0.0),
        energy_cost_usd=energy_cost,
        export_revenue_usd=export_revenue,
        da_rt_arbitrage_usd=da_rt,
        regd_revenue_usd=regd_rev,
        five_cp_cost_usd=five_cp_cost,
        degradation_usd=degradation,
        demand_cost_usd=demand_cost,
        net_cost_usd=net,
        peak_import_kw=peak,
        five_cp_peak_kw=five_cp_peak,
        feasible=feasible,
        notes=notes,
    )


def _trajectory_feasible(soc: np.ndarray, battery_kw: np.ndarray, battery: BatteryAsset) -> bool:
    if soc.size == 0:
        return False
    if np.any(soc < battery.reserve_soc - 1e-6) or np.any(soc > battery.soc_max + 1e-6):
        return False
    if np.any(np.abs(battery_kw) > battery.power_limit_kw + 1e-6):
        return False
    return True


def tariff_only_dispatch(
    fcst: ForecastResult,
    zone: str = "PEPCO",
    battery: BatteryAsset | None = None,
) -> BidPlan:
    """Baseline: rooftop self-consumption plus naive TOU peak shaving, no PJM products."""
    battery = battery or BatteryAsset()
    zone_market = normalize_zone(zone)
    market = build_market_series(fcst.timestamps, zone, fcst.load_kw.p90)
    n = fcst.n_steps
    dt = STEP_HOURS
    soc_path = np.zeros(n + 1, dtype=float)
    soc_path[0] = float(np.clip(battery.soc, battery.reserve_soc, battery.soc_max))
    batt = np.zeros(n, dtype=float)
    imp = np.zeros(n, dtype=float)
    exp = np.zeros(n, dtype=float)
    net = fcst.load_kw.p50 - fcst.solar_kw.p50
    peak_rate = float(np.max(market.retail_usd_per_kwh))
    for i in range(n):
        soc = soc_path[i]
        desired = 0.0
        if net[i] < 0.0:
            desired = net[i]  # charge surplus solar
        elif market.retail_usd_per_kwh[i] >= peak_rate - 1e-9 and net[i] > 0.0:
            desired = min(net[i], battery.power_limit_kw)  # shave retail peak
        elif market.retail_usd_per_kwh[i] <= zone_market.retail_offpeak_usd_per_kwh + 1e-9:
            desired = -0.35 * battery.power_limit_kw
        batt[i] = _clip_battery_power(desired, soc, battery, dt)
        soc_path[i + 1] = _apply_soc(soc, batt[i], battery, dt)
        imp[i], exp[i], _, _ = _settle_interval(
            float(net[i]),
            batt[i],
            float(market.retail_usd_per_kwh[i]),
            zone_market.export_credit_fraction * float(market.retail_usd_per_kwh[i]),
            dt,
        )
    zeros = np.zeros(n, dtype=float)
    return _plan_from_trajectory(
        timestamps=fcst.timestamps,
        zone=zone,
        battery_kw=batt,
        soc=soc_path[1:],
        import_kw=imp,
        export_kw=exp,
        da_bid=zeros,
        rt_bid=zeros,
        regd_mw=zeros,
        market=market,
        zone_market=zone_market,
        battery=battery,
        notes="tariff-only self-consumption baseline",
    )


def _hours_to_next_five_cp(i: int, five_cp_mask: np.ndarray) -> float | None:
    future = np.flatnonzero(five_cp_mask[i:])
    if future.size == 0:
        return None
    return float(future[0]) * STEP_HOURS


def _risk_aware_desired_power(
    i: int,
    fcst: ForecastResult,
    market: MarketSeries,
    battery: BatteryAsset,
    soc: float,
    da_rank: np.ndarray,
    import_cap_kw: float,
) -> tuple[float, float]:
    """Return (desired battery kW, RegD MW). Discharge is positive."""
    p50_net = float(fcst.net_load_kw.p50[i])
    p90_net = float(fcst.net_load_kw.p90[i])
    p10_net = float(fcst.net_load_kw.p10[i])
    p10_solar = float(fcst.solar_kw.p10[i])
    da = float(market.da_usd_per_kwh[i])
    rt = float(market.rt_usd_per_kwh[i])
    retail = float(market.retail_usd_per_kwh[i])
    cheap = da_rank[i] <= 0.35 or retail <= 0.085
    expensive = da_rank[i] >= 0.70 or retail >= 0.12
    lead_5cp = _hours_to_next_five_cp(i, market.five_cp_mask)
    peak_rate = float(np.max(market.retail_usd_per_kwh))
    desired = 0.0

    # Always absorb surplus solar.
    if p50_net < 0.0:
        desired = p50_net

    # Cover P50 net load on expensive retail hours; hedge toward P90 when 5CP risk is live.
    if p50_net > 0.0 and (retail >= peak_rate - 1e-9 or market.five_cp_mask[i] or expensive):
        cover = p90_net if market.five_cp_mask[i] else p50_net
        desired = min(max(cover, 0.0), battery.power_limit_kw)

    # Overnight / cheap DA refill, capped so charging cannot set a new demand peak.
    if cheap and not market.five_cp_mask[i] and soc < 0.88 and p50_net >= 0.0:
        room_kw = max(0.0, import_cap_kw - p50_net)
        if room_kw > 15.0:
            desired = -min(0.55 * battery.power_limit_kw, room_kw)

    # If DA is rich and the battery is healthy after covering load, export a slice.
    if expensive and da >= 0.055 and soc > battery.reserve_soc + 0.18 and not market.five_cp_mask[i]:
        desired = max(desired, min(battery.power_limit_kw, max(p50_net, 0.0) + 40.0))

    # Hold a little energy when RT is expected to print well above DA.
    if rt > da + 0.012 and desired > max(p50_net, 0.0) + 5.0 and not market.five_cp_mask[i]:
        desired = max(p50_net, 0.0) + 0.5 * (desired - max(p50_net, 0.0))

    # Keep the islanding floor intact unless a 5CP interval still has uncovered P90 load.
    headroom_kwh = max(0.0, (soc - battery.reserve_soc) * battery.capacity_kwh)
    if desired > 0.0 and headroom_kwh < 0.06 * battery.capacity_kwh and not market.five_cp_mask[i]:
        desired = min(desired, max(p10_net, 0.0))

    # Offer residual inverter capacity as RegD when energy headroom exists.
    residual_power = max(0.0, battery.power_limit_kw - abs(desired))
    energy_for_reg_kwh = min(
        max(0.0, (soc - battery.reserve_soc) * battery.capacity_kwh),
        max(0.0, (battery.soc_max - soc) * battery.capacity_kwh),
    )
    reg_kw_cap = min(residual_power, energy_for_reg_kwh / max(STEP_HOURS * 0.55, 1e-6) * 0.35)
    solar_uncertainty = float(fcst.solar_kw.p90[i] - fcst.solar_kw.p10[i])
    offer_reg = (not market.five_cp_mask[i]) and (cheap or solar_uncertainty > 20.0 or not expensive)
    if p10_solar < 5.0 and p50_net > 0.0:
        reg_kw_cap *= 0.75
    if lead_5cp is not None and 0.0 < lead_5cp <= 3.0:
        offer_reg = False
    if soc <= battery.reserve_soc + 0.03 or soc >= battery.soc_max - 0.02:
        offer_reg = False
    regd_mw = (reg_kw_cap / 1000.0) if offer_reg else 0.0
    return desired, max(0.0, regd_mw)


def solve_bids(
    fcst: ForecastResult,
    zone: str = "PEPCO",
    battery: BatteryAsset | None = None,
) -> BidPlan:
    """Risk-aware PJM energy, RegD, and 5CP bids under battery invariants."""
    battery = battery or BatteryAsset()
    zone_market = normalize_zone(zone)
    market = build_market_series(fcst.timestamps, zone, fcst.load_kw.p90)
    n = fcst.n_steps
    dt = STEP_HOURS
    da_rank = np.argsort(np.argsort(market.da_lmp_usd_per_mwh)) / max(n - 1, 1)
    soc_path = np.zeros(n + 1, dtype=float)
    soc_path[0] = float(np.clip(battery.soc, battery.reserve_soc, battery.soc_max))
    batt = np.zeros(n, dtype=float)
    imp = np.zeros(n, dtype=float)
    exp = np.zeros(n, dtype=float)
    da_bid = np.zeros(n, dtype=float)
    rt_bid = np.zeros(n, dtype=float)
    regd = np.zeros(n, dtype=float)
    net_p50 = fcst.net_load_kw.p50
    # Keep wholesale charging from setting a demand peak above the P90 net-load envelope.
    import_cap_kw = float(max(np.quantile(np.maximum(fcst.net_load_kw.p90, 0.0), 0.90), 180.0))

    for i in range(n):
        desired, regd_mw = _risk_aware_desired_power(
            i, fcst, market, battery, soc_path[i], da_rank, import_cap_kw
        )
        # Keep RegD from violating the C-rate after the energy setpoint.
        batt[i] = _clip_battery_power(desired, soc_path[i], battery, dt)
        residual_kw = max(0.0, battery.power_limit_kw - abs(batt[i]))
        regd[i] = min(regd_mw, residual_kw / 1000.0)
        soc_path[i + 1] = _apply_soc(soc_path[i], batt[i], battery, dt)
        # Conservative settlement uses P50 net load; P90 is used only for the bid hedge.
        settle_net = float(net_p50[i])
        imp[i], exp[i], _, _ = _settle_interval(
            settle_net,
            batt[i],
            float(market.retail_usd_per_kwh[i]),
            float(market.da_usd_per_kwh[i]),
            dt,
        )
        scheduled = exp[i] - imp[i]
        # Split the energy position: most volume in DA, residual held for RT.
        if market.rt_lmp_usd_per_mwh[i] > market.da_lmp_usd_per_mwh[i] + 8.0 and scheduled > 0.0:
            da_bid[i] = 0.62 * scheduled
        elif market.rt_lmp_usd_per_mwh[i] + 6.0 < market.da_lmp_usd_per_mwh[i] and scheduled < 0.0:
            da_bid[i] = 0.70 * scheduled
        else:
            da_bid[i] = 0.88 * scheduled
        rt_bid[i] = scheduled - da_bid[i]

    return _plan_from_trajectory(
        timestamps=fcst.timestamps,
        zone=zone,
        battery_kw=batt,
        soc=soc_path[1:],
        import_kw=imp,
        export_kw=exp,
        da_bid=da_bid,
        rt_bid=rt_bid,
        regd_mw=regd,
        market=market,
        zone_market=zone_market,
        battery=battery,
        notes="risk-aware PJM DA/RT + RegD + 5CP bids",
    )


def run_benchmark(
    zone: str = "PEPCO",
    *,
    horizon_hours: int = 48,
    start: datetime | None = None,
    seed: int = 7,
    battery: BatteryAsset | None = None,
    site: SiteConfig | None = None,
) -> BenchmarkReport:
    battery = battery or BatteryAsset()
    site = site or SiteConfig()
    start = start or datetime(2026, 7, 13, 0, 0, tzinfo=MARYLAND_TZ)
    fcst, accuracy, artifacts = evaluate_forecast(start, horizon_hours=horizon_hours, site=site, seed=seed)
    market_plan = solve_bids(fcst, zone=zone, battery=battery)
    baseline = tariff_only_dispatch(fcst, zone=zone, battery=battery)
    reduction = baseline.net_cost_usd - market_plan.net_cost_usd
    pct = 100.0 * reduction / abs(baseline.net_cost_usd) if abs(baseline.net_cost_usd) > 1e-9 else 0.0
    revenue_uplift = (
        market_plan.regd_revenue_usd
        + market_plan.export_revenue_usd
        + market_plan.da_rt_arbitrage_usd
        - baseline.export_revenue_usd
    )
    return BenchmarkReport(
        zone=normalize_zone(zone).zone,
        horizon_hours=horizon_hours,
        market=market_plan,
        baseline=baseline,
        cost_reduction_usd=reduction,
        cost_reduction_pct=pct,
        revenue_uplift_usd=revenue_uplift,
        forecast_mae_net_kw=accuracy.net_load.mae,
        extras={
            "solar_mae": accuracy.solar.mae,
            "load_mae": accuracy.load.mae,
            "persistence_solar_mae": accuracy.persistence_solar.mae,
            "persistence_load_mae": accuracy.persistence_load.mae,
            "solar_crps": accuracy.solar.crps,
            "load_crps": accuracy.load.crps,
            "truth_peak_load_kw": float(np.max(artifacts["truth_load"])),
        },
    )


def format_benchmark_table(report: BenchmarkReport) -> str:
    m = report.market
    b = report.baseline
    lines = [
        f"PJM wholesale benchmark  zone={report.zone}  horizon={report.horizon_hours}h  step=15min",
        "",
        f"{'metric':<28} {'tariff-only':>14} {'pjm-market':>14} {'delta':>12}",
        "-" * 72,
        f"{'energy cost USD':<28} {b.energy_cost_usd:14.2f} {m.energy_cost_usd:14.2f} {m.energy_cost_usd - b.energy_cost_usd:12.2f}",
        f"{'export revenue USD':<28} {b.export_revenue_usd:14.2f} {m.export_revenue_usd:14.2f} {m.export_revenue_usd - b.export_revenue_usd:12.2f}",
        f"{'DA/RT arbitrage USD':<28} {b.da_rt_arbitrage_usd:14.2f} {m.da_rt_arbitrage_usd:14.2f} {m.da_rt_arbitrage_usd - b.da_rt_arbitrage_usd:12.2f}",
        f"{'RegD mileage revenue USD':<28} {b.regd_revenue_usd:14.2f} {m.regd_revenue_usd:14.2f} {m.regd_revenue_usd - b.regd_revenue_usd:12.2f}",
        f"{'5CP capacity cost USD':<28} {b.five_cp_cost_usd:14.2f} {m.five_cp_cost_usd:14.2f} {m.five_cp_cost_usd - b.five_cp_cost_usd:12.2f}",
        f"{'degradation USD':<28} {b.degradation_usd:14.2f} {m.degradation_usd:14.2f} {m.degradation_usd - b.degradation_usd:12.2f}",
        f"{'demand charge USD':<28} {b.demand_cost_usd:14.2f} {m.demand_cost_usd:14.2f} {m.demand_cost_usd - b.demand_cost_usd:12.2f}",
        f"{'net cost USD':<28} {b.net_cost_usd:14.2f} {m.net_cost_usd:14.2f} {m.net_cost_usd - b.net_cost_usd:12.2f}",
        f"{'peak import kW':<28} {b.peak_import_kw:14.2f} {m.peak_import_kw:14.2f} {m.peak_import_kw - b.peak_import_kw:12.2f}",
        f"{'5CP peak import kW':<28} {b.five_cp_peak_kw:14.2f} {m.five_cp_peak_kw:14.2f} {m.five_cp_peak_kw - b.five_cp_peak_kw:12.2f}",
        "",
        f"cost reduction: {report.cost_reduction_usd:.2f} USD ({report.cost_reduction_pct:.1f}%)",
        f"wholesale revenue uplift: {report.revenue_uplift_usd:.2f} USD",
        f"net-load P50 MAE: {report.forecast_mae_net_kw:.2f} kW",
        f"market plan feasible: {m.feasible}   baseline feasible: {b.feasible}",
    ]
    return "\n".join(lines)


def default_forecast(horizon_hours: int = 48, seed: int = 7) -> ForecastResult:
    start = datetime(2026, 7, 13, 0, 0, tzinfo=MARYLAND_TZ)
    from market_forecast.forecaster import build_history, generate_weather

    _, hist_solar, hist_load = build_history(start, days=7, site=SiteConfig(), seed=seed)
    future = fifteen_minute_index(start, horizon_hours)
    weather = generate_weather(future, seed=seed + 101, forecast_error=True)
    return forecast(
        start,
        horizon_hours=horizon_hours,
        weather=weather,
        history_solar_kw=hist_solar,
        history_load_kw=hist_load,
        seed=seed,
    )
