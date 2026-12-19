"""Deterministic building + neighborhood DER plant model."""

from __future__ import annotations

from dataclasses import dataclass, field
from random import Random


@dataclass
class NeighborhoodPlant:
    seed: int = 7
    zone_temp_f: float = 73.8
    supply_air_f: float = 56.2
    return_air_f: float = 74.0
    chw_supply_f: float = 44.3
    lighting_w: float = 4200.0
    inverter_w: tuple[float, float, float] = (18000.0, 16500.0, 17250.0)
    voltage_pu: float = 1.01
    frequency_hz: float = 60.01
    bess_soc_pct: float = 68.0
    bess_power_w: float = 0.0
    meter_kw: float = 42.5
    evse_current_a: float = 24.0
    evse_energy_kwh: float = 18.4
    outdoor_f: float = 88.0
    _rng: Random = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self._rng = Random(self.seed)

    def step(
        self,
        dt_s: float,
        *,
        zone_setpoint_f: float = 74.0,
        supply_setpoint_f: float = 55.0,
        lighting_pct: float = 90.0,
        evse_current_a: float = 24.0,
        bess_power_w: float = 0.0,
        inverter_export_w: tuple[float, float, float] | None = None,
    ) -> None:
        noise = self._rng.uniform(-0.05, 0.05)
        # First-order zone response toward setpoint, with outdoor load.
        load = 0.015 * (self.outdoor_f - self.zone_temp_f)
        control = 0.04 * (zone_setpoint_f - self.zone_temp_f)
        self.zone_temp_f += (load + control) * dt_s + noise
        self.supply_air_f += 0.2 * (supply_setpoint_f - self.supply_air_f) * dt_s
        self.return_air_f = self.zone_temp_f + 0.4
        self.chw_supply_f += 0.1 * (44.0 - self.chw_supply_f) * dt_s
        self.lighting_w = 46.0 * lighting_pct
        if inverter_export_w is not None:
            self.inverter_w = inverter_export_w
        self.bess_power_w = bess_power_w
        self.bess_soc_pct = min(95.0, max(5.0, self.bess_soc_pct - (bess_power_w / 500_000.0) * dt_s * 100.0 / 3600.0 * 50))
        self.evse_current_a = evse_current_a
        self.evse_energy_kwh += (evse_current_a * 240.0 / 1000.0) * dt_s / 3600.0
        pv = sum(self.inverter_w) / 1000.0
        building = 35.0 + self.lighting_w / 1000.0 + max(0.0, 74.0 - self.zone_temp_f)
        ev = evse_current_a * 240.0 / 1000.0
        bess_kw = bess_power_w / 1000.0
        self.meter_kw = building + ev - pv - bess_kw
        self.voltage_pu = 1.00 + 0.01 * (pv / 80.0) + self._rng.uniform(-0.002, 0.002)
        self.frequency_hz = 60.0 + self._rng.uniform(-0.01, 0.01)
