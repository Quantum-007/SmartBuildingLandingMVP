"""Battery SoC dynamics, C-rate limits, and degradation accounting."""

from __future__ import annotations

import numpy as np

from mpc_optimizer.types import BatteryParams


def soc_step(
    soc: float,
    p_ch_kw: float,
    p_dis_kw: float,
    params: BatteryParams,
    dt_hours: float,
) -> float:
    delta = (params.eta_charge * p_ch_kw - p_dis_kw / params.eta_discharge) * dt_hours
    return soc + delta / params.capacity_kwh


def rollout_soc(
    soc0: float,
    p_ch_kw: np.ndarray,
    p_dis_kw: np.ndarray,
    params: BatteryParams,
    dt_hours: float,
) -> np.ndarray:
    n = len(p_ch_kw)
    soc = np.empty(n + 1)
    soc[0] = soc0
    for t in range(n):
        soc[t + 1] = soc_step(float(soc[t]), float(p_ch_kw[t]), float(p_dis_kw[t]), params, dt_hours)
    return soc


def throughput_kwh(p_ch_kw: np.ndarray, p_dis_kw: np.ndarray, dt_hours: float) -> float:
    return float(np.sum(p_ch_kw + p_dis_kw) * dt_hours)


def degradation_cost_usd(
    p_ch_kw: np.ndarray,
    p_dis_kw: np.ndarray,
    params: BatteryParams,
    dt_hours: float,
) -> float:
    return params.degradation_usd_per_kwh * throughput_kwh(p_ch_kw, p_dis_kw, dt_hours)


def equivalent_full_cycles(
    p_ch_kw: np.ndarray,
    p_dis_kw: np.ndarray,
    params: BatteryParams,
    dt_hours: float,
) -> float:
    discharged = float(np.sum(p_dis_kw) * dt_hours)
    return discharged / params.capacity_kwh


def assert_soc_invariants(
    soc: np.ndarray,
    p_ch_kw: np.ndarray,
    p_dis_kw: np.ndarray,
    params: BatteryParams,
    dt_hours: float,
    *,
    reserve_floor: float | None = None,
    atol: float = 1e-6,
) -> None:
    if np.any(p_ch_kw < -atol) or np.any(p_dis_kw < -atol):
        raise AssertionError("battery power must be non-negative")
    if np.any(p_ch_kw - params.p_charge_limit_kw > atol):
        raise AssertionError("charge C-rate / inverter limit violated")
    if np.any(p_dis_kw - params.p_discharge_limit_kw > atol):
        raise AssertionError("discharge C-rate / inverter limit violated")
    if np.any(soc < params.soc_min - atol) or np.any(soc > params.soc_max + atol):
        raise AssertionError("SoC left [soc_min, soc_max]")
    floor = params.soc_min if reserve_floor is None else reserve_floor
    if np.any(soc[1:] < floor - atol):
        raise AssertionError("SoC reserve floor violated")
    replay = rollout_soc(float(soc[0]), p_ch_kw, p_dis_kw, params, dt_hours)
    if np.max(np.abs(replay - soc)) > 5e-5:
        raise AssertionError("SoC trajectory is inconsistent with charge/discharge power")
