"""Typed domain objects for the feeder digital twin."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Mapping


class Season(str, Enum):
    SUMMER_HEATWAVE = "summer_heatwave"
    WINTER_FREEZE = "winter_freeze"
    SHOULDER = "shoulder"


class NodeKind(str, Enum):
    SUBSTATION = "substation"
    FEEDER = "feeder"
    SMART_BUILDING = "smart_building"
    TOWNHOME = "townhome"
    APARTMENT = "apartment"
    CLINIC = "clinic"
    COMMUNITY_CENTER = "community_center"
    EV_CHARGER = "ev_charger"
    MIXED_USE = "mixed_use"
    SOLAR_HOME = "solar_home"


class SolverKind(str, Enum):
    LINDISTFLOW = "lindistflow"
    DISTFLOW = "distflow"


CRITICAL_KINDS = frozenset(
    {NodeKind.CLINIC, NodeKind.COMMUNITY_CENTER, NodeKind.SMART_BUILDING}
)
CUSTOMER_KINDS = frozenset(
    {
        NodeKind.SMART_BUILDING,
        NodeKind.TOWNHOME,
        NodeKind.APARTMENT,
        NodeKind.CLINIC,
        NodeKind.COMMUNITY_CENTER,
        NodeKind.EV_CHARGER,
        NodeKind.MIXED_USE,
        NodeKind.SOLAR_HOME,
    }
)


@dataclass(frozen=True)
class Bus:
    idx: int
    name: str
    kind: NodeKind
    p_kw: float = 0.0
    q_kvar: float = 0.0
    is_critical: bool = False
    customers: int = 1
    solar_kw: float = 0.0
    battery_kwh: float = 0.0
    battery_kw: float = 0.0
    transformer_kva: float = 0.0


@dataclass(frozen=True)
class Branch:
    idx: int
    name: str
    from_bus: int
    to_bus: int
    r_ohm: float
    x_ohm: float
    rating_kva: float
    length_mi: float = 0.0
    is_open: bool = False


@dataclass(frozen=True)
class Transformer:
    idx: int
    name: str
    bus_id: int
    rating_kva: float
    r_pu_xfmr: float = 0.010
    x_pu_xfmr: float = 0.055
    no_load_kw: float = 0.4


@dataclass
class BusPowerFlow:
    bus_id: int
    name: str
    v_pu: float
    p_net_kw: float
    q_net_kvar: float
    energized: bool
    ansi_violation: bool


@dataclass
class BranchPowerFlow:
    branch_id: int
    name: str
    from_bus: int
    to_bus: int
    p_kw: float
    q_kvar: float
    p_loss_kw: float
    q_loss_kvar: float
    current_a: float
    loading_pct: float
    reverse_flow: bool


@dataclass
class PowerFlowResult:
    converged: bool
    iterations: int
    solver: str
    slack_bus: int
    buses: list[BusPowerFlow]
    branches: list[BranchPowerFlow]
    slack_p_kw: float
    slack_q_kvar: float
    total_loss_kw: float
    min_v_pu: float
    max_v_pu: float
    ansi_violation_buses: list[int]
    reverse_power_flow: bool
    unenergized_buses: list[int] = field(default_factory=list)

    def bus_voltage(self, bus_id: int) -> float:
        for bus in self.buses:
            if bus.bus_id == bus_id:
                return bus.v_pu
        raise KeyError(bus_id)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ThermalState:
    top_oil_c: float
    hot_spot_c: float
    load_factor: float
    overload: bool
    hotspot_alarm: bool
    emergency: bool


@dataclass
class WeatherPoint:
    hour: int
    temp_c: float
    ghi_wm2: float
    cloud_fraction: float
    humidity: float


@dataclass
class LoadSnapshot:
    hour: int
    p_kw: dict[int, float]
    q_kvar: dict[int, float]
    solar_kw: dict[int, float]
    building_export_kw: float


@dataclass
class IslandingReport:
    feasible: bool
    black_start_ok: bool
    served_buses: list[int]
    unserved_buses: list[int]
    reserve_kw: float
    frequency_hz: float
    min_v_pu: float
    notes: list[str]


@dataclass
class ResilienceMetrics:
    saidi_minutes: float
    saifi: float
    voltage_violation_rate: float
    unserved_energy_kwh: float
    critical_node_uptime_pct: float


@dataclass
class MonteCarloReport:
    seed: int
    trials: int
    season: str
    hours: int
    baseline: ResilienceMetrics
    twin: ResilienceMetrics
    saidi_improvement_pct: float
    saifi_improvement_pct: float
    trial_records: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "seed": self.seed,
            "trials": self.trials,
            "season": self.season,
            "hours": self.hours,
            "baseline": asdict(self.baseline),
            "twin": asdict(self.twin),
            "saidi_improvement_pct": self.saidi_improvement_pct,
            "saifi_improvement_pct": self.saifi_improvement_pct,
            "trial_records": self.trial_records,
        }


def mapping_to_jsonable(value: Mapping[str, Any] | dict[str, Any]) -> dict[str, Any]:
    return dict(value)
