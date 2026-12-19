"""Validated telemetry frames for buildings, microgrid meters, and inverters."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Annotated, Any, Literal, Union

from pydantic import BaseModel, Field, TypeAdapter, field_validator


class AlertSeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


SEVERITY_RANK = {
    AlertSeverity.INFO: 0,
    AlertSeverity.WARNING: 1,
    AlertSeverity.CRITICAL: 2,
}


class FrameType(str, Enum):
    BUILDING_SENSOR = "building_sensor"
    MICROGRID_METER = "microgrid_meter"
    INVERTER_STATUS = "inverter_status"


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class _FrameBase(BaseModel):
    ts: datetime = Field(default_factory=utcnow)
    severity: AlertSeverity = AlertSeverity.INFO
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("ts")
    @classmethod
    def _ensure_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)


class BuildingSensorFrame(_FrameBase):
    frame_type: Literal[FrameType.BUILDING_SENSOR] = FrameType.BUILDING_SENSOR
    building_id: str = Field(min_length=1, max_length=128)
    neighborhood_block: str | None = Field(default=None, max_length=128)
    device_id: str = Field(min_length=1, max_length=128)
    sensor_type: str = Field(min_length=1, max_length=64)
    value: float
    unit: str = Field(min_length=1, max_length=32)


class MicrogridMeterFrame(_FrameBase):
    frame_type: Literal[FrameType.MICROGRID_METER] = FrameType.MICROGRID_METER
    neighborhood_block: str = Field(min_length=1, max_length=128)
    meter_id: str = Field(min_length=1, max_length=128)
    building_id: str | None = Field(default=None, max_length=128)
    import_kw: float = Field(ge=0)
    export_kw: float = Field(ge=0)
    voltage_v: float = Field(gt=0)
    frequency_hz: float = Field(gt=0)
    power_factor: float = Field(ge=-1, le=1)


class InverterStatusFrame(_FrameBase):
    frame_type: Literal[FrameType.INVERTER_STATUS] = FrameType.INVERTER_STATUS
    building_id: str = Field(min_length=1, max_length=128)
    neighborhood_block: str | None = Field(default=None, max_length=128)
    inverter_id: str = Field(min_length=1, max_length=128)
    dc_power_kw: float
    ac_power_kw: float
    efficiency: float = Field(ge=0, le=1.5)
    temperature_c: float
    status: Literal["online", "derated", "fault", "offline"]
    fault_code: str | None = Field(default=None, max_length=64)


TelemetryFrame = Annotated[
    Union[BuildingSensorFrame, MicrogridMeterFrame, InverterStatusFrame],
    Field(discriminator="frame_type"),
]

_FRAME_ADAPTER: TypeAdapter[TelemetryFrame] = TypeAdapter(TelemetryFrame)


class TelemetryEvent(BaseModel):
    seq: int
    ingested_at: datetime
    frame: TelemetryFrame

    def to_wire(self) -> dict[str, Any]:
        payload = self.frame.model_dump(mode="json")
        payload["seq"] = self.seq
        payload["ingested_at"] = self.ingested_at.isoformat()
        return payload


class IngestBatch(BaseModel):
    frames: list[TelemetryFrame] = Field(min_length=1)


def parse_frame(payload: dict[str, Any]) -> TelemetryFrame:
    return _FRAME_ADAPTER.validate_python(payload)


def frame_building_id(frame: TelemetryFrame) -> str | None:
    return getattr(frame, "building_id", None)


def frame_block(frame: TelemetryFrame) -> str | None:
    return getattr(frame, "neighborhood_block", None)


def frame_device_id(frame: TelemetryFrame) -> str:
    if isinstance(frame, BuildingSensorFrame):
        return frame.device_id
    if isinstance(frame, MicrogridMeterFrame):
        return frame.meter_id
    return frame.inverter_id
