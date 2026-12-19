"""Neighborhood load, solar, EV, and smart-building dispatch profiles."""

from __future__ import annotations

import math

from feeder_twin.network import FeederNetwork
from feeder_twin.types import LoadSnapshot, NodeKind, WeatherPoint


def _clip(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def _residential_shape(hour: int) -> float:
    morning = math.exp(-0.5 * ((hour - 7.5) / 1.6) ** 2)
    evening = math.exp(-0.5 * ((hour - 19.0) / 2.1) ** 2)
    night = 0.38
    return _clip(night + 0.42 * morning + 0.62 * evening, 0.30, 1.15)


def _commercial_shape(hour: int) -> float:
    if 7 <= hour <= 19:
        return 0.55 + 0.45 * math.sin((hour - 7) / 12.0 * math.pi)
    return 0.28


def _clinic_shape(hour: int) -> float:
    return 0.62 if 7 <= hour <= 20 else 0.48


def _civic_shape(hour: int) -> float:
    return 0.70 if 8 <= hour <= 21 else 0.32


def _ev_shape(hour: int) -> float:
    evening = math.exp(-0.5 * ((hour - 18.5) / 1.8) ** 2)
    overnight = 0.22 if hour >= 22 or hour <= 5 else 0.08
    workplace = 0.35 if 9 <= hour <= 16 else 0.0
    return _clip(overnight + workplace + 0.85 * evening, 0.05, 1.20)


def _hvac_kw(kind: NodeKind, peak_kw: float, temp_c: float) -> float:
    if kind in {NodeKind.EV_CHARGER}:
        return 0.0
    cooling = max(0.0, temp_c - 22.0) * 0.045 * peak_kw
    heating = max(0.0, 16.0 - temp_c) * 0.038 * peak_kw
    return cooling + heating


def _solar_kw(capacity_kw: float, weather: WeatherPoint) -> float:
    if capacity_kw <= 0.0:
        return 0.0
    cell_temp = weather.temp_c + 0.03 * weather.ghi_wm2
    temp_derate = 1.0 - 0.004 * max(0.0, cell_temp - 25.0)
    return max(0.0, capacity_kw * (weather.ghi_wm2 / 1000.0) * temp_derate)


def _base_shape(kind: NodeKind, hour: int) -> float:
    if kind is NodeKind.SMART_BUILDING:
        return _commercial_shape(hour)
    if kind is NodeKind.CLINIC:
        return _clinic_shape(hour)
    if kind is NodeKind.COMMUNITY_CENTER:
        return _civic_shape(hour)
    if kind is NodeKind.EV_CHARGER:
        return _ev_shape(hour)
    if kind is NodeKind.MIXED_USE:
        return 0.55 * _commercial_shape(hour) + 0.45 * _residential_shape(hour)
    return _residential_shape(hour)


def snapshot_loads(
    network: FeederNetwork,
    weather: WeatherPoint,
    building_battery_kw: float = 0.0,
) -> LoadSnapshot:
    """Net bus injections. Positive P is consumption; negative P is export."""
    p_kw: dict[int, float] = {}
    q_kvar: dict[int, float] = {}
    solar_kw: dict[int, float] = {}
    building_export = 0.0
    hour = weather.hour

    for bus in network.buses:
        if bus.kind in {NodeKind.SUBSTATION, NodeKind.FEEDER}:
            p_kw[bus.idx] = 0.0
            q_kvar[bus.idx] = 0.0
            solar_kw[bus.idx] = 0.0
            continue
        native = bus.p_kw * _base_shape(bus.kind, hour) + _hvac_kw(bus.kind, bus.p_kw, weather.temp_c)
        solar = _solar_kw(bus.solar_kw, weather)
        dispatch = building_battery_kw if bus.kind is NodeKind.SMART_BUILDING else 0.0
        net = native - solar - dispatch
        pf_q = 0.33 if bus.kind is not NodeKind.EV_CHARGER else 0.20
        p_kw[bus.idx] = net
        q_kvar[bus.idx] = abs(native) * pf_q
        solar_kw[bus.idx] = solar
        if bus.kind is NodeKind.SMART_BUILDING:
            building_export = max(0.0, -net)

    return LoadSnapshot(
        hour=hour,
        p_kw=p_kw,
        q_kvar=q_kvar,
        solar_kw=solar_kw,
        building_export_kw=building_export,
    )


def building_dispatch_kw(
    network: FeederNetwork,
    weather: WeatherPoint,
    islanded: bool = False,
    soc: float = 0.65,
) -> float:
    """Positive discharge, negative charge, bounded by inverter rating and SOC."""
    building = next(b for b in network.buses if b.kind is NodeKind.SMART_BUILDING)
    native = building.p_kw * _commercial_shape(weather.hour) + _hvac_kw(
        building.kind, building.p_kw, weather.temp_c
    )
    solar = _solar_kw(building.solar_kw, weather)
    surplus = solar - native
    rating = building.battery_kw
    if islanded:
        # Grid-forming discharge covers residual island deficit after solar.
        return _clip(max(0.0, native - solar), 0.0, rating if soc > 0.12 else 0.0)
    if surplus > 40.0 and soc < 0.92:
        return -_clip(surplus * 0.55, 0.0, rating)
    peak_hour = weather.hour in {17, 18, 19, 20} or weather.temp_c >= 33.0 or weather.temp_c <= -4.0
    if peak_hour and soc > 0.25:
        return _clip(max(native - solar, 0.0) * 0.45, 0.0, rating)
    return 0.0


def day_ahead_snapshots(
    network: FeederNetwork,
    weather: list[WeatherPoint],
    islanded: bool = False,
) -> list[LoadSnapshot]:
    soc = 0.65
    building = next(b for b in network.buses if b.kind is NodeKind.SMART_BUILDING)
    snaps: list[LoadSnapshot] = []
    for pt in weather:
        dispatch = building_dispatch_kw(network, pt, islanded=islanded, soc=soc)
        snaps.append(snapshot_loads(network, pt, building_battery_kw=dispatch))
        if building.battery_kwh > 0.0:
            soc = _clip(soc - dispatch / building.battery_kwh, 0.08, 0.98)
    return snaps
