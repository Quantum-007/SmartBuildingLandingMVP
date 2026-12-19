"""Exact discrete-time 2R2C thermal mass model."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.linalg import expm, solve

from mpc_optimizer.types import ThermalParams


@dataclass(frozen=True)
class DiscreteThermalModel:
    ad: np.ndarray
    bd_q: np.ndarray
    ed_out: np.ndarray
    dt_hours: float

    def step(
        self,
        tz_c: float,
        tm_c: float,
        q_thermal_kw: float,
        t_out_c: float,
    ) -> tuple[float, float]:
        state = np.array([tz_c, tm_c], dtype=float)
        nxt = self.ad @ state + self.bd_q * q_thermal_kw + self.ed_out * t_out_c
        return float(nxt[0]), float(nxt[1])

    def rollout(
        self,
        tz0: float,
        tm0: float,
        q_thermal_kw: np.ndarray,
        t_out_c: np.ndarray,
    ) -> tuple[np.ndarray, np.ndarray]:
        n = len(q_thermal_kw)
        tz = np.empty(n + 1)
        tm = np.empty(n + 1)
        tz[0] = tz0
        tm[0] = tm0
        for t in range(n):
            tz[t + 1], tm[t + 1] = self.step(tz[t], tm[t], float(q_thermal_kw[t]), float(t_out_c[t]))
        return tz, tm


def continuous_matrices(params: ThermalParams) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    cz = params.c_z_kwh_per_k
    cm = params.c_m_kwh_per_k
    roa = params.r_oa_k_per_kw
    rzm = params.r_zm_k_per_kw
    a = np.array(
        [
            [-(1.0 / roa + 1.0 / rzm) / cz, 1.0 / (cz * rzm)],
            [1.0 / (cm * rzm), -1.0 / (cm * rzm)],
        ],
        dtype=float,
    )
    b_q = np.array([1.0 / cz, 0.0], dtype=float)
    e_out = np.array([1.0 / (cz * roa), 0.0], dtype=float)
    return a, b_q, e_out


def discretize_2r2c(params: ThermalParams, dt_hours: float) -> DiscreteThermalModel:
    """Zero-order-hold exact discretization of the 2R2C network."""
    if dt_hours <= 0:
        raise ValueError("dt_hours must be positive")
    a, b_q, e_out = continuous_matrices(params)
    ad = expm(a * dt_hours)
    # ∫_0^dt exp(A τ) dτ = A^{-1} (Ad - I)
    integral = solve(a, ad - np.eye(2))
    return DiscreteThermalModel(
        ad=ad,
        bd_q=integral @ b_q,
        ed_out=integral @ e_out,
        dt_hours=dt_hours,
    )


def hvac_thermal_kw(
    p_cool_kw: float,
    p_heat_kw: float,
    q_chp_kw: float,
    cop_cool: float,
    cop_heat: float,
) -> float:
    return cop_heat * p_heat_kw - cop_cool * p_cool_kw + q_chp_kw


def cop_from_outdoor(t_out_c: np.ndarray, season_hint: str | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Air-source heat-pump COP curves vs outdoor dry-bulb temperature."""
    t = np.asarray(t_out_c, dtype=float)
    cop_cool = np.clip(3.8 - 0.045 * np.maximum(t - 24.0, 0.0), 2.2, 4.2)
    cop_heat = np.clip(3.4 + 0.06 * np.minimum(t - 8.0, 0.0), 1.4, 3.8)
    if season_hint == "winter":
        cop_heat = np.clip(cop_heat, 1.35, 3.6)
    return cop_cool, cop_heat
