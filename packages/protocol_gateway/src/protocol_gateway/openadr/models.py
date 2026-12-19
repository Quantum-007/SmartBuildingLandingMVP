"""OpenADR 2.0b event models used by the Maryland VEN client."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum

from protocol_gateway.types import MarylandUtility


class EventStatus(str, Enum):
    NONE = "none"
    FAR = "far"
    NEAR = "near"
    ACTIVE = "active"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class OptType(str, Enum):
    OPT_IN = "optIn"
    OPT_OUT = "optOut"


class SignalType(str, Enum):
    LEVEL = "level"
    DELTA = "delta"
    SETPOINT = "setpoint"
    MULTIPLIER = "multiplier"


@dataclass(frozen=True)
class EventSignal:
    signal_id: str
    signal_name: str
    signal_type: SignalType
    current_value: float
    units: str = "kW"


@dataclass(frozen=True)
class DrEvent:
    event_id: str
    modification_number: int
    market_context: str
    status: EventStatus
    start: datetime
    duration: timedelta
    signals: tuple[EventSignal, ...]
    utility: MarylandUtility | None = None
    response_required: str = "always"
    priority: int = 1
    test_event: bool = False

    @property
    def end(self) -> datetime:
        return self.start + self.duration

    def shed_kw(self) -> float:
        total = 0.0
        for signal in self.signals:
            if signal.signal_name.upper() in {"LOAD_DISPATCH", "LOAD_CONTROL", "SIMPLE"}:
                total += abs(signal.current_value)
        return total


@dataclass
class CreatedEvent:
    event_id: str
    modification_number: int
    opt: OptType
    response_code: int = 200
    description: str = "OK"


@dataclass
class VenIdentity:
    ven_id: str
    ven_name: str
    utility: MarylandUtility
    resource_ids: tuple[str, ...] = field(default_factory=tuple)
