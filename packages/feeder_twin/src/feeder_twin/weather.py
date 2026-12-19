"""Maryland Chesapeake weather generator for feeder studies."""

from __future__ import annotations

import math

import numpy as np

from feeder_twin.constants import CLIMATE
from feeder_twin.types import Season, WeatherPoint


def generate_weather(
    season: Season | str,
    hours: int = 24,
    seed: int = 0,
    start_hour: int = 0,
) -> list[WeatherPoint]:
    """Hourly dry-bulb, GHI, cloud fraction, and humidity for a Maryland season."""
    if hours <= 0:
        raise ValueError("hours must be positive")
    key = Season(season).value
    climate = CLIMATE[key]
    rng = np.random.default_rng(seed)
    points: list[WeatherPoint] = []
    cloud_state = float(climate["cloud_mean"])
    for i in range(hours):
        hour = (start_hour + i) % 24
        # Peak temperature mid-afternoon, GHI centered on solar noon.
        diurnal = math.sin((hour - 9) / 24.0 * 2.0 * math.pi)
        temp = climate["t_mean_c"] + climate["t_amp_c"] * diurnal
        temp += float(rng.normal(0.0, 0.45))
        solar_elev = max(0.0, math.sin((hour - 6) / 12.0 * math.pi)) if 6 <= hour <= 18 else 0.0
        cloud_state = 0.72 * cloud_state + 0.28 * float(climate["cloud_mean"])
        cloud_state += float(rng.normal(0.0, 0.06))
        cloud_state = min(0.95, max(0.02, cloud_state))
        ghi = climate["ghi_peak"] * solar_elev * (1.0 - 0.75 * cloud_state)
        ghi = max(0.0, ghi)
        humidity = float(climate["rh"]) + 0.04 * math.sin((hour - 4) / 24.0 * 2.0 * math.pi)
        humidity = min(0.98, max(0.25, humidity + float(rng.normal(0.0, 0.015))))
        points.append(
            WeatherPoint(
                hour=hour,
                temp_c=temp,
                ghi_wm2=ghi,
                cloud_fraction=cloud_state,
                humidity=humidity,
            )
        )
    return points


def apply_cloud_transient(
    weather: list[WeatherPoint],
    hour_index: int,
    depth: float = 0.7,
) -> list[WeatherPoint]:
    """Attenuate GHI at one hour to emulate a Chesapeake cloud bank."""
    if not (0.0 <= depth <= 1.0):
        raise ValueError("depth must be in [0, 1]")
    out: list[WeatherPoint] = []
    for i, pt in enumerate(weather):
        if i == hour_index:
            out.append(
                WeatherPoint(
                    hour=pt.hour,
                    temp_c=pt.temp_c - 1.2 * depth,
                    ghi_wm2=pt.ghi_wm2 * (1.0 - depth),
                    cloud_fraction=min(0.98, pt.cloud_fraction + depth * 0.5),
                    humidity=pt.humidity,
                )
            )
        else:
            out.append(pt)
    return out
