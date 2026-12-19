"""IEEE C57.91 distribution-transformer thermal model."""

from __future__ import annotations

import math
from dataclasses import dataclass

from feeder_twin.constants import (
    DEFAULT_DELTA_THETA_H_R,
    DEFAULT_DELTA_THETA_TO_R,
    DEFAULT_LOSS_RATIO_R,
    DEFAULT_OIL_EXPONENT_N,
    DEFAULT_TAU_TO_H,
    DEFAULT_TAU_W_H,
    DEFAULT_WINDING_EXPONENT_M,
    HOTSPOT_EMERGENCY_C,
    HOTSPOT_NORMAL_C,
    TOP_OIL_ALARM_C,
)
from feeder_twin.types import ThermalState


@dataclass
class TransformerThermalModel:
    """Top-oil and winding hot-spot dynamics from IEEE C57.91 Clause 7."""

    rating_kva: float
    delta_theta_to_r: float = DEFAULT_DELTA_THETA_TO_R
    delta_theta_h_r: float = DEFAULT_DELTA_THETA_H_R
    loss_ratio_r: float = DEFAULT_LOSS_RATIO_R
    n: float = DEFAULT_OIL_EXPONENT_N
    m: float = DEFAULT_WINDING_EXPONENT_M
    tau_to_h: float = DEFAULT_TAU_TO_H
    tau_w_h: float = DEFAULT_TAU_W_H
    top_oil_c: float = 40.0
    hot_spot_c: float = 50.0

    def ultimate_top_oil_rise(self, load_factor: float) -> float:
        k = max(load_factor, 0.0)
        ratio = (k * k * self.loss_ratio_r + 1.0) / (self.loss_ratio_r + 1.0)
        return self.delta_theta_to_r * (ratio**self.n)

    def ultimate_hot_spot_rise(self, load_factor: float) -> float:
        k = max(load_factor, 0.0)
        return self.delta_theta_h_r * (k ** (2.0 * self.m))

    def ultimate_temperatures(self, load_factor: float, ambient_c: float) -> tuple[float, float]:
        top = ambient_c + self.ultimate_top_oil_rise(load_factor)
        hot = top + self.ultimate_hot_spot_rise(load_factor)
        return top, hot

    def step(self, dt_h: float, load_kva: float, ambient_c: float) -> ThermalState:
        if dt_h <= 0.0:
            raise ValueError("dt_h must be positive")
        k = 0.0 if self.rating_kva <= 0.0 else max(load_kva, 0.0) / self.rating_kva
        d_to_u = self.ultimate_top_oil_rise(k)
        d_h_u = self.ultimate_hot_spot_rise(k)
        decay_to = math.exp(-dt_h / self.tau_to_h)
        decay_w = math.exp(-dt_h / self.tau_w_h)
        prev_top = self.top_oil_c
        prev_rise = self.hot_spot_c - prev_top
        top_oil_u = ambient_c + d_to_u
        self.top_oil_c = top_oil_u + (prev_top - top_oil_u) * decay_to
        new_rise = d_h_u + (prev_rise - d_h_u) * decay_w
        self.hot_spot_c = self.top_oil_c + new_rise
        return self.snapshot(k)

    def snapshot(self, load_factor: float) -> ThermalState:
        return ThermalState(
            top_oil_c=self.top_oil_c,
            hot_spot_c=self.hot_spot_c,
            load_factor=load_factor,
            overload=load_factor > 1.0,
            hotspot_alarm=self.hot_spot_c > HOTSPOT_NORMAL_C or self.top_oil_c > TOP_OIL_ALARM_C,
            emergency=self.hot_spot_c > HOTSPOT_EMERGENCY_C,
        )

    def reset(self, ambient_c: float, load_factor: float = 0.0) -> ThermalState:
        top, hot = self.ultimate_temperatures(load_factor, ambient_c)
        self.top_oil_c = top
        self.hot_spot_c = hot
        return self.snapshot(load_factor)


def simulate_thermal_trace(
    rating_kva: float,
    load_kva: list[float],
    ambient_c: list[float],
    dt_h: float = 1.0,
) -> list[ThermalState]:
    if len(load_kva) != len(ambient_c):
        raise ValueError("load and ambient traces must have equal length")
    model = TransformerThermalModel(rating_kva=rating_kva)
    model.reset(ambient_c[0] if ambient_c else 25.0, 0.0)
    out: list[ThermalState] = []
    for load, amb in zip(load_kva, ambient_c, strict=True):
        out.append(model.step(dt_h, load, amb))
    return out
