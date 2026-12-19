"""Shared strongly typed models for telemetry, commands, and site topology."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Mapping


class ProtocolKind(str, Enum):
    BACNET_IP = "bacnet_ip"
    MODBUS_TCP = "modbus_tcp"
    OPENADR_2_0B = "openadr_2_0b"
    IEEE_2030_5 = "ieee_2030_5"


class Quality(str, Enum):
    GOOD = "good"
    STALE = "stale"
    QUARANTINED = "quarantined"
    FAULT = "fault"


class AssetKind(str, Enum):
    AHU = "ahu"
    VAV = "vav"
    CHILLER = "chiller"
    THERMOSTAT = "thermostat"
    LIGHTING_PANEL = "lighting_panel"
    INVERTER = "inverter"
    BESS = "bess"
    METER = "meter"
    EVSE = "evse"


class MarylandUtility(str, Enum):
    PEPCO = "pepco"
    BGE = "bge"
    PJM = "pjm"


UTILITY_MARKET_CONTEXT: Mapping[MarylandUtility, str] = {
    MarylandUtility.PEPCO: "https://dr.pepco.com/maryland",
    MarylandUtility.BGE: "https://dr.bge.com/maryland",
    MarylandUtility.PJM: "https://dr.pjm.com/sync-reserve",
}


@dataclass(frozen=True)
class TelemetryPoint:
    point_id: str
    value: float
    unit: str
    timestamp: datetime
    quality: Quality
    source: ProtocolKind
    asset_id: str = ""


@dataclass(frozen=True)
class WriteResult:
    point_id: str
    requested: float
    applied: float
    clamped: bool
    released: bool = False
    priority: int | None = None
    message: str = ""


@dataclass(frozen=True)
class DeviceEndpoint:
    device_id: str
    kind: AssetKind
    protocol: ProtocolKind
    host: str
    port: int
    unit_id: int = 1
    metadata: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class SiteInventory:
    site_id: str
    timezone: str
    utility: MarylandUtility
    devices: tuple[DeviceEndpoint, ...]
