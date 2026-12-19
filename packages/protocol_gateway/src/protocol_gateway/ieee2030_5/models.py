"""IEEE 2030.5 DER control models."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class DerControlMode(str, Enum):
    FIXED_W = "opModFixedW"
    MAX_LIM_W = "opModMaxLimW"
    VOLT_VAR = "opModVoltVar"
    FREQ_WATT = "opModFreqWatt"
    TARGET_W = "opModTargetW"


@dataclass(frozen=True)
class CurvePoint:
    x: float
    y: float


@dataclass(frozen=True)
class DerCurve:
    curve_id: str
    mode: DerControlMode
    x_unit: str
    y_unit: str
    points: tuple[CurvePoint, ...]
    y_ref: float = 1.0

    def __post_init__(self) -> None:
        if len(self.points) < 2:
            raise ValueError("DER curve requires at least two points")
        xs = [point.x for point in self.points]
        if xs != sorted(xs):
            raise ValueError("DER curve x values must be sorted ascending")


@dataclass(frozen=True)
class DerControl:
    control_id: str
    der_id: str
    mode: DerControlMode
    value: float | None = None
    curve: DerCurve | None = None
    primacy: int = 1


@dataclass
class DerAsset:
    der_id: str
    nameplate_w: float
    max_var: float
    export_limit_w: float
    measured_w: float = 0.0
    measured_v_pu: float = 1.0
    measured_hz: float = 60.0
    commanded_w: float = 0.0
    commanded_var: float = 0.0


@dataclass(frozen=True)
class DispatchResult:
    der_id: str
    active_power_w: float
    reactive_power_var: float
    export_limit_w: float
    limited_by: tuple[str, ...] = field(default_factory=tuple)
