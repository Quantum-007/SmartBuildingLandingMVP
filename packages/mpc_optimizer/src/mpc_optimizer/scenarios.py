"""Deterministic Maryland neighborhood forecasts and default asset data."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from mpc_optimizer.tariffs import build_tariff_series, season_from_month
from mpc_optimizer.thermal import cop_from_outdoor
from mpc_optimizer.types import (
    BatteryParams,
    ChpParams,
    ComfortBounds,
    FlexLoadParams,
    ForecastSeries,
    HvacLimits,
    LoadTiers,
    MicrogridProblem,
    ModeName,
    PenaltyWeights,
    ScenarioName,
    ThermalParams,
    UtilityName,
)

DT_HOURS = 0.25


@dataclass(frozen=True)
class NeighborhoodAssets:
    thermal: ThermalParams
    battery: BatteryParams
    chp: ChpParams
    hvac: HvacLimits
    pv_nameplate_kw: float
    ev_energy_kwh: float
    ev_p_max_kw: float
    hp_energy_kwh: float
    hp_p_max_kw: float


def default_assets(scenario: ScenarioName) -> NeighborhoodAssets:
    winter = scenario == "winter_polar_vortex"
    # Neighborhood-equivalent envelope sized so design-day HVAC can hold ASHRAE bands.
    thermal = ThermalParams(
        r_oa_k_per_kw=0.078,
        r_zm_k_per_kw=0.028,
        c_z_kwh_per_k=22.0,
        c_m_kwh_per_k=145.0,
        t_z0_c=21.4 if winter else 24.2,
        t_m0_c=21.0 if winter else 24.6,
    )
    battery = BatteryParams(
        capacity_kwh=820.0,
        p_charge_max_kw=360.0,
        p_discharge_max_kw=360.0,
        eta_charge=0.9487,
        eta_discharge=0.9487,
        soc_min=0.10,
        soc_max=0.95,
        soc_reserve=0.28,
        soc_init=0.62 if winter else 0.58,
        degradation_usd_per_kwh=0.038,
        c_rate_max=0.50,
        soc_terminal_min=0.30,
    )
    chp = ChpParams(
        p_max_kw=140.0,
        heat_to_power_ratio=1.25,
        fuel_usd_per_kwh_e=0.092 if winter else 0.088,
    )
    hvac = HvacLimits(p_cool_max_kw=240.0, p_heat_max_kw=260.0 if winter else 210.0)
    return NeighborhoodAssets(
        thermal=thermal,
        battery=battery,
        chp=chp,
        hvac=hvac,
        pv_nameplate_kw=340.0,
        ev_energy_kwh=96.0,
        ev_p_max_kw=60.0,
        hp_energy_kwh=48.0,
        hp_p_max_kw=28.0,
    )


def _hours_array(n_steps: int, dt_hours: float, start_hour: float = 0.0) -> np.ndarray:
    idx = np.arange(n_steps, dtype=float)
    return np.mod(start_hour + idx * dt_hours, 24.0)


def summer_heatwave_day(n_day: int = 96) -> dict[str, np.ndarray]:
    hours = _hours_array(n_day, DT_HOURS)
    # Hot night, peak late afternoon Maryland heatwave.
    outdoor = 27.5 + 9.8 * np.sin((hours - 9.0) / 24.0 * 2.0 * np.pi) + 0.6 * np.sin(hours)
    outdoor = np.clip(outdoor, 26.0, 38.5)
    solar_shape = np.clip(np.sin((hours - 6.0) / 13.0 * np.pi), 0.0, None) ** 1.15
    pv = 340.0 * 0.92 * solar_shape
    internal = 38.0 + 22.0 * ((hours >= 7.0) & (hours < 19.0)) + 8.0 * ((hours >= 17.0) & (hours < 22.0))
    solar_gain = 55.0 * solar_shape
    occupied = ((hours >= 7.0) & (hours < 22.0)).astype(bool)
    # ASHRAE-like occupied cooling band, with overnight pre-cool headroom.
    t_min = np.where(occupied, 22.0, 21.0)
    t_max = np.where(occupied, 25.8, 26.5)
    clinic = 28.0 + 6.0 * ((hours >= 7.0) & (hours < 20.0))
    community = 16.0 + 10.0 * ((hours >= 8.0) & (hours < 21.0))
    residential = 42.0 + 18.0 * ((hours >= 17.0) & (hours < 23.0)) + 8.0 * ((hours >= 6.0) & (hours < 8.0))
    discretionary = 35.0 + 40.0 * ((hours >= 11.0) & (hours < 20.0)) + 15.0 * ((hours >= 18.0) & (hours < 22.0))
    return {
        "hours": hours,
        "outdoor": outdoor,
        "pv": pv,
        "internal": internal,
        "solar_gain": solar_gain,
        "occupied": occupied,
        "t_min": t_min,
        "t_max": t_max,
        "tier1": clinic + community,
        "tier2": residential,
        "tier3": discretionary,
    }


def winter_polar_vortex_day(n_day: int = 96) -> dict[str, np.ndarray]:
    hours = _hours_array(n_day, DT_HOURS)
    outdoor = -8.5 + 4.2 * np.sin((hours - 8.5) / 24.0 * 2.0 * np.pi)
    outdoor = np.clip(outdoor, -14.5, -3.0)
    solar_shape = np.clip(np.sin((hours - 7.3) / 9.6 * np.pi), 0.0, None) ** 1.25
    pv = 340.0 * 0.48 * solar_shape
    internal = 34.0 + 18.0 * ((hours >= 7.0) & (hours < 18.0)) + 10.0 * ((hours >= 17.0) & (hours < 22.0))
    solar_gain = 18.0 * solar_shape
    occupied = ((hours >= 6.5) & (hours < 22.0)).astype(bool)
    t_min = np.where(occupied, 20.0, 18.6)
    t_max = np.where(occupied, 23.6, 24.4)
    clinic = 30.0 + 7.0 * ((hours >= 7.0) & (hours < 20.0))
    community = 18.0 + 12.0 * ((hours >= 7.0) & (hours < 21.0))
    residential = 48.0 + 22.0 * ((hours >= 6.0) & (hours < 9.0)) + 26.0 * ((hours >= 17.0) & (hours < 23.0))
    discretionary = 28.0 + 22.0 * ((hours >= 9.0) & (hours < 21.0))
    return {
        "hours": hours,
        "outdoor": outdoor,
        "pv": pv,
        "internal": internal,
        "solar_gain": solar_gain,
        "occupied": occupied,
        "t_min": t_min,
        "t_max": t_max,
        "tier1": clinic + community,
        "tier2": residential,
        "tier3": discretionary,
    }


def _flex_windows(hours: np.ndarray, scenario: ScenarioName) -> tuple[np.ndarray, np.ndarray]:
    # EV fleet plugs in after the commute; DHW heat pump can run most hours.
    ev = (hours >= 17.0) | (hours < 7.0)
    if scenario == "summer_heatwave":
        hp = (hours < 16.0) | (hours >= 21.0)
    else:
        hp = np.ones(hours.size, dtype=bool)
    return ev.astype(bool), hp.astype(bool)


def build_scenario(
    scenario: ScenarioName = "summer_heatwave",
    utility: UtilityName | str = "pepco",
    *,
    hours: int = 24,
    mode: ModeName = "grid",
    weekday: bool = True,
    five_cp: bool | None = None,
    ratchet_kw: float = 180.0,
    start_hour: float = 0.0,
) -> MicrogridProblem:
    if hours not in (24, 48) and hours % 24 != 0:
        if hours <= 0 or hours > 48:
            raise ValueError("horizon hours must be in 1..48")
    n_steps = int(round(hours / DT_HOURS))
    if n_steps < 1:
        raise ValueError("horizon too short")
    day = summer_heatwave_day() if scenario == "summer_heatwave" else winter_polar_vortex_day()
    hours_of_day = _hours_array(n_steps, DT_HOURS, start_hour=start_hour)
    slot = np.rint(np.mod(hours_of_day, 24.0) / DT_HOURS).astype(int) % 96

    outdoor = day["outdoor"][slot]
    pv = day["pv"][slot]
    internal = day["internal"][slot]
    solar_gain = day["solar_gain"][slot]
    occupied = day["occupied"][slot]
    t_min = day["t_min"][slot]
    t_max = day["t_max"][slot]
    cop_cool, cop_heat = cop_from_outdoor(outdoor, "winter" if scenario == "winter_polar_vortex" else "summer")
    ev_avail, hp_avail = _flex_windows(hours_of_day, scenario)
    assets = default_assets(scenario)
    month = 7 if scenario == "summer_heatwave" else 1
    season = season_from_month(month)
    use_5cp = scenario == "summer_heatwave" if five_cp is None else five_cp
    tariff = build_tariff_series(
        utility,
        hours_of_day,
        season=season,
        weekday=weekday,
        five_cp_hours=(16.0, 18.0) if use_5cp else None,
        ratchet_kw=ratchet_kw,
    )
    # Scale daily flexible energy with horizon length.
    day_frac = hours / 24.0
    flex = FlexLoadParams(
        ev_energy_kwh=assets.ev_energy_kwh * day_frac,
        ev_p_max_kw=assets.ev_p_max_kw,
        ev_available=ev_avail,
        hp_energy_kwh=assets.hp_energy_kwh * day_frac,
        hp_p_max_kw=assets.hp_p_max_kw,
        hp_available=hp_avail,
    )
    penalties = PenaltyWeights()
    if mode == "island":
        penalties = PenaltyWeights(
            shed_tier1_usd_per_kwh=40_000.0,
            shed_tier2_usd_per_kwh=3_500.0,
            shed_tier3_usd_per_kwh=55.0,
            comfort_usd_per_deg_step=120.0,
        )
    return MicrogridProblem(
        dt_hours=DT_HOURS,
        thermal=assets.thermal,
        comfort=ComfortBounds(t_min_c=t_min, t_max_c=t_max, occupied=occupied),
        battery=assets.battery,
        chp=assets.chp,
        hvac=assets.hvac,
        flex=flex,
        loads=LoadTiers(tier1_kw=day["tier1"][slot], tier2_kw=day["tier2"][slot], tier3_kw=day["tier3"][slot]),
        forecast=ForecastSeries(
            outdoor_temp_c=outdoor,
            pv_kw=pv,
            internal_gain_kw=internal,
            solar_gain_kw=solar_gain,
            cop_cool=cop_cool,
            cop_heat=cop_heat,
            hour_of_day=hours_of_day,
        ),
        tariff=tariff,
        mode=mode,
        penalties=penalties,
        allow_comfort_slack=True,
        name=f"{scenario}:{utility}:{hours}h:{mode}",
    )


def island_problem(problem: MicrogridProblem, *, stressed: bool = False) -> MicrogridProblem:
    from dataclasses import replace

    # EV and DHW charging are discretionary during an outage.
    flex = replace(problem.flex, ev_energy_kwh=0.0, hp_energy_kwh=0.0)
    battery = problem.battery
    chp = problem.chp
    loads = problem.loads
    if stressed:
        battery = replace(battery, soc_init=min(battery.soc_init, 0.42), soc_reserve=battery.soc_min)
        chp = replace(chp, p_max_kw=min(chp.p_max_kw, 70.0))
        loads = replace(
            loads,
            tier1_kw=problem.loads.tier1_kw * 1.15,
            tier2_kw=problem.loads.tier2_kw * 1.25,
            tier3_kw=problem.loads.tier3_kw * 1.35,
        )
    return MicrogridProblem(
        dt_hours=problem.dt_hours,
        thermal=problem.thermal,
        comfort=problem.comfort,
        battery=battery,
        chp=chp,
        hvac=problem.hvac,
        flex=flex,
        loads=loads,
        forecast=problem.forecast,
        tariff=problem.tariff,
        mode="island",
        penalties=PenaltyWeights(
            shed_tier1_usd_per_kwh=40_000.0,
            shed_tier2_usd_per_kwh=3_500.0,
            shed_tier3_usd_per_kwh=55.0,
            comfort_usd_per_deg_step=120.0,
        ),
        allow_comfort_slack=True,
        name=problem.name.replace(":grid", ":island") if problem.name.endswith(":grid") else problem.name + ":island",
    )
