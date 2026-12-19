"""Typed problem, asset, tariff, and result models."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal

import numpy as np

UtilityName = Literal["pepco", "bge", "delmarva"]
SeasonName = Literal["summer", "winter", "shoulder"]
ScenarioName = Literal["summer_heatwave", "winter_polar_vortex"]
ModeName = Literal["grid", "island"]


def _as_float_array(values: Any, n: int, name: str) -> np.ndarray:
    arr = np.asarray(values, dtype=float).reshape(-1)
    if arr.size != n:
        raise ValueError(f"{name} must have length {n}, got {arr.size}")
    if not np.all(np.isfinite(arr)):
        raise ValueError(f"{name} contains non-finite values")
    return arr


@dataclass(frozen=True)
class ThermalParams:
    """Lumped 2R2C building envelope: outdoor -- R_oa -- zone -- R_zm -- mass."""

    r_oa_k_per_kw: float
    r_zm_k_per_kw: float
    c_z_kwh_per_k: float
    c_m_kwh_per_k: float
    t_z0_c: float
    t_m0_c: float
    q_hvac_cool_cop: float = 3.2
    q_hvac_heat_cop: float = 2.8

    def __post_init__(self) -> None:
        for name in (
            "r_oa_k_per_kw",
            "r_zm_k_per_kw",
            "c_z_kwh_per_k",
            "c_m_kwh_per_k",
            "q_hvac_cool_cop",
            "q_hvac_heat_cop",
        ):
            if getattr(self, name) <= 0:
                raise ValueError(f"{name} must be positive")


@dataclass(frozen=True)
class ComfortBounds:
    t_min_c: np.ndarray
    t_max_c: np.ndarray
    occupied: np.ndarray

    def __post_init__(self) -> None:
        n = len(self.t_min_c)
        object.__setattr__(self, "t_min_c", _as_float_array(self.t_min_c, n, "t_min_c"))
        object.__setattr__(self, "t_max_c", _as_float_array(self.t_max_c, n, "t_max_c"))
        object.__setattr__(self, "occupied", np.asarray(self.occupied, dtype=bool).reshape(-1))
        if self.occupied.size != n:
            raise ValueError("occupied mask length mismatch")
        if np.any(self.t_min_c >= self.t_max_c):
            raise ValueError("comfort t_min must be strictly below t_max")


@dataclass(frozen=True)
class BatteryParams:
    capacity_kwh: float
    p_charge_max_kw: float
    p_discharge_max_kw: float
    eta_charge: float
    eta_discharge: float
    soc_min: float
    soc_max: float
    soc_reserve: float
    soc_init: float
    degradation_usd_per_kwh: float
    c_rate_max: float
    soc_terminal_min: float | None = None

    def __post_init__(self) -> None:
        if self.capacity_kwh <= 0:
            raise ValueError("battery capacity must be positive")
        if not (0 < self.eta_charge <= 1 and 0 < self.eta_discharge <= 1):
            raise ValueError("battery efficiencies must be in (0, 1]")
        if not (0 <= self.soc_min < self.soc_max <= 1):
            raise ValueError("invalid SoC bounds")
        if not (self.soc_min <= self.soc_reserve <= self.soc_max):
            raise ValueError("reserve SoC must lie inside [soc_min, soc_max]")
        if not (self.soc_min <= self.soc_init <= self.soc_max):
            raise ValueError("initial SoC must lie inside [soc_min, soc_max]")
        if self.c_rate_max <= 0:
            raise ValueError("c_rate_max must be positive")
        if self.degradation_usd_per_kwh < 0:
            raise ValueError("degradation cost cannot be negative")

    @property
    def p_charge_limit_kw(self) -> float:
        return min(self.p_charge_max_kw, self.c_rate_max * self.capacity_kwh)

    @property
    def p_discharge_limit_kw(self) -> float:
        return min(self.p_discharge_max_kw, self.c_rate_max * self.capacity_kwh)

    @property
    def round_trip_efficiency(self) -> float:
        return self.eta_charge * self.eta_discharge

    @property
    def terminal_soc_floor(self) -> float:
        if self.soc_terminal_min is None:
            return self.soc_reserve
        return float(self.soc_terminal_min)


@dataclass(frozen=True)
class ChpParams:
    p_max_kw: float
    heat_to_power_ratio: float
    fuel_usd_per_kwh_e: float
    p_min_kw: float = 0.0

    def __post_init__(self) -> None:
        if self.p_max_kw < 0 or self.p_min_kw < 0 or self.p_min_kw > self.p_max_kw:
            raise ValueError("invalid CHP power limits")
        if self.heat_to_power_ratio < 0 or self.fuel_usd_per_kwh_e < 0:
            raise ValueError("invalid CHP heat ratio or fuel cost")


@dataclass(frozen=True)
class FlexLoadParams:
    ev_energy_kwh: float
    ev_p_max_kw: float
    ev_available: np.ndarray
    hp_energy_kwh: float
    hp_p_max_kw: float
    hp_available: np.ndarray

    def __post_init__(self) -> None:
        n = len(self.ev_available)
        object.__setattr__(self, "ev_available", np.asarray(self.ev_available, dtype=bool).reshape(-1))
        object.__setattr__(self, "hp_available", np.asarray(self.hp_available, dtype=bool).reshape(-1))
        if self.hp_available.size != n:
            raise ValueError("EV/HP availability length mismatch")
        if self.ev_energy_kwh < 0 or self.hp_energy_kwh < 0:
            raise ValueError("flexible energy targets cannot be negative")
        if self.ev_p_max_kw < 0 or self.hp_p_max_kw < 0:
            raise ValueError("flexible power limits cannot be negative")


@dataclass(frozen=True)
class HvacLimits:
    p_cool_max_kw: float
    p_heat_max_kw: float

    def __post_init__(self) -> None:
        if self.p_cool_max_kw < 0 or self.p_heat_max_kw < 0:
            raise ValueError("HVAC limits cannot be negative")


@dataclass(frozen=True)
class LoadTiers:
    """Non-HVAC neighborhood load split by islanding priority."""

    tier1_kw: np.ndarray
    tier2_kw: np.ndarray
    tier3_kw: np.ndarray

    def __post_init__(self) -> None:
        n = len(self.tier1_kw)
        object.__setattr__(self, "tier1_kw", _as_float_array(self.tier1_kw, n, "tier1_kw"))
        object.__setattr__(self, "tier2_kw", _as_float_array(self.tier2_kw, n, "tier2_kw"))
        object.__setattr__(self, "tier3_kw", _as_float_array(self.tier3_kw, n, "tier3_kw"))
        if np.any(self.tier1_kw < -1e-9) or np.any(self.tier2_kw < -1e-9) or np.any(self.tier3_kw < -1e-9):
            raise ValueError("tier loads must be non-negative")

    @property
    def total_kw(self) -> np.ndarray:
        return self.tier1_kw + self.tier2_kw + self.tier3_kw


@dataclass(frozen=True)
class TariffSeries:
    utility: UtilityName
    import_usd_per_kwh: np.ndarray
    export_usd_per_kwh: np.ndarray
    demand_usd_per_kw: float
    ratchet_kw: float
    five_cp_mask: np.ndarray
    five_cp_adder_usd_per_kwh: float
    season: SeasonName

    def __post_init__(self) -> None:
        n = len(self.import_usd_per_kwh)
        object.__setattr__(
            self, "import_usd_per_kwh", _as_float_array(self.import_usd_per_kwh, n, "import_usd_per_kwh")
        )
        object.__setattr__(
            self, "export_usd_per_kwh", _as_float_array(self.export_usd_per_kwh, n, "export_usd_per_kwh")
        )
        object.__setattr__(self, "five_cp_mask", np.asarray(self.five_cp_mask, dtype=bool).reshape(-1))
        if self.five_cp_mask.size != n:
            raise ValueError("5CP mask length mismatch")
        if self.demand_usd_per_kw < 0 or self.ratchet_kw < 0:
            raise ValueError("demand charge and ratchet must be non-negative")

    @property
    def effective_import_usd_per_kwh(self) -> np.ndarray:
        adder = np.where(self.five_cp_mask, self.five_cp_adder_usd_per_kwh, 0.0)
        return self.import_usd_per_kwh + adder


@dataclass(frozen=True)
class ForecastSeries:
    outdoor_temp_c: np.ndarray
    pv_kw: np.ndarray
    internal_gain_kw: np.ndarray
    solar_gain_kw: np.ndarray
    cop_cool: np.ndarray
    cop_heat: np.ndarray
    hour_of_day: np.ndarray

    def __post_init__(self) -> None:
        n = len(self.outdoor_temp_c)
        for name in (
            "outdoor_temp_c",
            "pv_kw",
            "internal_gain_kw",
            "solar_gain_kw",
            "cop_cool",
            "cop_heat",
            "hour_of_day",
        ):
            object.__setattr__(self, name, _as_float_array(getattr(self, name), n, name))
        if np.any(self.pv_kw < -1e-9):
            raise ValueError("PV forecast must be non-negative")
        if np.any(self.cop_cool <= 0) or np.any(self.cop_heat <= 0):
            raise ValueError("COP forecasts must be positive")

    @property
    def n_steps(self) -> int:
        return int(self.outdoor_temp_c.size)


@dataclass(frozen=True)
class PenaltyWeights:
    shed_tier1_usd_per_kwh: float = 25_000.0
    shed_tier2_usd_per_kwh: float = 2_500.0
    shed_tier3_usd_per_kwh: float = 40.0
    comfort_usd_per_deg_step: float = 80.0
    curtail_usd_per_kwh: float = 0.002
    simultaneous_grid_usd_per_kw: float = 0.0


@dataclass(frozen=True)
class MicrogridProblem:
    dt_hours: float
    thermal: ThermalParams
    comfort: ComfortBounds
    battery: BatteryParams
    chp: ChpParams
    hvac: HvacLimits
    flex: FlexLoadParams
    loads: LoadTiers
    forecast: ForecastSeries
    tariff: TariffSeries
    mode: ModeName = "grid"
    penalties: PenaltyWeights = field(default_factory=PenaltyWeights)
    allow_comfort_slack: bool = True
    name: str = "unnamed"

    def __post_init__(self) -> None:
        if self.dt_hours <= 0:
            raise ValueError("dt_hours must be positive")
        n = self.forecast.n_steps
        if n < 1:
            raise ValueError("horizon must contain at least one step")
        if len(self.comfort.t_min_c) != n:
            raise ValueError("comfort horizon mismatch")
        if len(self.loads.tier1_kw) != n:
            raise ValueError("load horizon mismatch")
        if len(self.tariff.import_usd_per_kwh) != n:
            raise ValueError("tariff horizon mismatch")
        if len(self.flex.ev_available) != n:
            raise ValueError("flex horizon mismatch")
        if self.mode not in ("grid", "island"):
            raise ValueError("mode must be 'grid' or 'island'")

    @property
    def n_steps(self) -> int:
        return self.forecast.n_steps

    @property
    def horizon_hours(self) -> float:
        return self.n_steps * self.dt_hours


@dataclass
class DispatchTrajectory:
    p_imp_kw: np.ndarray
    p_exp_kw: np.ndarray
    p_ch_kw: np.ndarray
    p_dis_kw: np.ndarray
    p_cool_kw: np.ndarray
    p_heat_kw: np.ndarray
    p_ev_kw: np.ndarray
    p_flex_hp_kw: np.ndarray
    p_chp_kw: np.ndarray
    q_chp_kw: np.ndarray
    p_curt_kw: np.ndarray
    shed1_kw: np.ndarray
    shed2_kw: np.ndarray
    shed3_kw: np.ndarray
    tz_c: np.ndarray
    tm_c: np.ndarray
    soc: np.ndarray
    comfort_lo_c: np.ndarray
    comfort_hi_c: np.ndarray

    def as_dict(self) -> dict[str, list[float]]:
        out: dict[str, list[float]] = {}
        for key, value in self.__dict__.items():
            out[key] = np.asarray(value, dtype=float).tolist()
        return out


@dataclass
class CostBreakdown:
    energy_import_usd: float
    energy_export_credit_usd: float
    demand_usd: float
    five_cp_usd: float
    fuel_usd: float
    degradation_usd: float
    shed_penalty_usd: float
    comfort_penalty_usd: float
    total_usd: float

    def as_dict(self) -> dict[str, float]:
        return asdict(self)


@dataclass
class DispatchResult:
    status: str
    success: bool
    objective_usd: float
    solve_time_s: float
    peak_import_kw: float
    trajectory: DispatchTrajectory
    costs: CostBreakdown
    message: str = ""
    solver: str = "highs"
    n_steps: int = 0
    dt_hours: float = 0.25
    mode: ModeName = "grid"
    extras: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "success": self.success,
            "objective_usd": self.objective_usd,
            "solve_time_s": self.solve_time_s,
            "peak_import_kw": self.peak_import_kw,
            "message": self.message,
            "solver": self.solver,
            "n_steps": self.n_steps,
            "dt_hours": self.dt_hours,
            "mode": self.mode,
            "costs": self.costs.as_dict(),
            "trajectory": self.trajectory.as_dict(),
            "extras": self.extras,
        }
