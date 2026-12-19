"""Typed Modbus register maps for neighborhood DER and metering assets."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Iterable, Mapping

from protocol_gateway.exceptions import ValidationError
from protocol_gateway.modbus.codec import (
    crc16_modbus,
    pack_float32,
    pack_int32,
    pack_scaled_int16,
    pack_uint16,
    registers_to_crc_bytes,
    unpack_float32,
    unpack_int32,
    unpack_scaled_int16,
    unpack_uint16,
)
from protocol_gateway.types import AssetKind


class RegisterTable(str, Enum):
    HOLDING = "holding"
    INPUT = "input"


class DataType(str, Enum):
    INT16 = "int16"
    UINT16 = "uint16"
    INT32 = "int32"
    FLOAT32 = "float32"


@dataclass(frozen=True)
class RegisterDef:
    name: str
    address: int
    table: RegisterTable
    dtype: DataType
    scale: float = 1.0
    offset: float = 0.0
    unit: str = ""
    writable: bool = False
    minimum: float | None = None
    maximum: float | None = None
    clamp_key: str = ""

    @property
    def count(self) -> int:
        return 2 if self.dtype in {DataType.INT32, DataType.FLOAT32} else 1


@dataclass(frozen=True)
class RegisterMap:
    asset_kind: AssetKind
    unit_id: int
    points: Mapping[str, RegisterDef]
    crc_address: int | None = None
    crc_table: RegisterTable = RegisterTable.INPUT
    crc_span: tuple[int, int] | None = None

    def point(self, name: str) -> RegisterDef:
        try:
            return self.points[name]
        except KeyError as exc:
            raise ValidationError(f"Unknown Modbus point {name}") from exc

    def names(self) -> tuple[str, ...]:
        return tuple(self.points)


def encode_point(defn: RegisterDef, value: float) -> list[int]:
    _check_bounds(defn, value)
    if defn.dtype == DataType.INT16:
        return [pack_scaled_int16(value, defn.scale, defn.offset)]
    if defn.dtype == DataType.UINT16:
        return [pack_uint16(value, defn.scale, defn.offset)]
    if defn.dtype == DataType.FLOAT32:
        return pack_float32(value)
    if defn.dtype == DataType.INT32:
        return pack_int32(int(round(value)))
    raise ValidationError(f"Unsupported dtype {defn.dtype}")


def decode_point(defn: RegisterDef, registers: list[int]) -> float:
    if len(registers) != defn.count:
        raise ValidationError(f"{defn.name} expected {defn.count} registers")
    if defn.dtype == DataType.INT16:
        value = unpack_scaled_int16(registers[0], defn.scale, defn.offset)
    elif defn.dtype == DataType.UINT16:
        value = unpack_uint16(registers[0], defn.scale, defn.offset)
    elif defn.dtype == DataType.FLOAT32:
        value = unpack_float32(registers)
    elif defn.dtype == DataType.INT32:
        value = float(unpack_int32(registers))
    else:
        raise ValidationError(f"Unsupported dtype {defn.dtype}")
    _check_bounds(defn, value)
    return value


def coalesce_ranges(addresses: Iterable[tuple[int, int]], max_count: int = 125) -> list[tuple[int, int]]:
    """Merge contiguous [start, count] spans without exceeding ``max_count``."""

    spans = sorted((start, start + count) for start, count in addresses)
    if not spans:
        return []
    merged: list[tuple[int, int]] = []
    cur_start, cur_end = spans[0]
    for start, end in spans[1:]:
        if start <= cur_end and (end - cur_start) <= max_count:
            cur_end = max(cur_end, end)
        else:
            merged.extend(_split(cur_start, cur_end, max_count))
            cur_start, cur_end = start, end
    merged.extend(_split(cur_start, cur_end, max_count))
    return merged


def crc_for_registers(registers: list[int]) -> int:
    return crc16_modbus(registers_to_crc_bytes(registers))


def inverter_map(unit_id: int = 1) -> RegisterMap:
    points = {
        "inverter.ac_power_w": RegisterDef(
            "inverter.ac_power_w", 0, RegisterTable.INPUT, DataType.FLOAT32, unit="W", minimum=-250000, maximum=250000
        ),
        "inverter.ac_voltage_v": RegisterDef(
            "inverter.ac_voltage_v", 2, RegisterTable.INPUT, DataType.UINT16, scale=0.1, unit="V", minimum=0, maximum=600
        ),
        "inverter.frequency_hz": RegisterDef(
            "inverter.frequency_hz", 3, RegisterTable.INPUT, DataType.UINT16, scale=0.01, unit="Hz", minimum=55, maximum=65
        ),
        "inverter.status": RegisterDef(
            "inverter.status", 4, RegisterTable.INPUT, DataType.UINT16, unit="enum", minimum=0, maximum=10
        ),
        "inverter.export_w": RegisterDef(
            "inverter.export_w",
            0,
            RegisterTable.HOLDING,
            DataType.FLOAT32,
            unit="W",
            writable=True,
            minimum=0,
            maximum=250000,
            clamp_key="inverter_export_w",
        ),
        "inverter.var": RegisterDef(
            "inverter.var",
            2,
            RegisterTable.HOLDING,
            DataType.FLOAT32,
            unit="var",
            writable=True,
            minimum=-150000,
            maximum=150000,
            clamp_key="inverter_var",
        ),
        "inverter.enable": RegisterDef(
            "inverter.enable",
            4,
            RegisterTable.HOLDING,
            DataType.UINT16,
            unit="bool",
            writable=True,
            minimum=0,
            maximum=1,
        ),
    }
    return RegisterMap(AssetKind.INVERTER, unit_id, points, crc_address=10, crc_span=(0, 5))


def bess_map(unit_id: int = 2) -> RegisterMap:
    points = {
        "bess.soc_pct": RegisterDef(
            "bess.soc_pct", 0, RegisterTable.INPUT, DataType.UINT16, scale=0.1, unit="%", minimum=0, maximum=100
        ),
        "bess.voltage_v": RegisterDef(
            "bess.voltage_v", 1, RegisterTable.INPUT, DataType.UINT16, scale=0.1, unit="V", minimum=0, maximum=1500
        ),
        "bess.current_a": RegisterDef(
            "bess.current_a", 2, RegisterTable.INPUT, DataType.INT16, scale=0.1, unit="A", minimum=-2000, maximum=2000
        ),
        "bess.temp_c": RegisterDef(
            "bess.temp_c", 3, RegisterTable.INPUT, DataType.INT16, scale=0.1, unit="degC", minimum=-20, maximum=80
        ),
        "bess.soh_pct": RegisterDef(
            "bess.soh_pct", 4, RegisterTable.INPUT, DataType.UINT16, scale=0.1, unit="%", minimum=0, maximum=100
        ),
        "bess.power_w": RegisterDef(
            "bess.power_w",
            0,
            RegisterTable.HOLDING,
            DataType.FLOAT32,
            unit="W",
            writable=True,
            minimum=-500000,
            maximum=500000,
            clamp_key="bess_power_w",
        ),
        "bess.mode": RegisterDef(
            "bess.mode",
            2,
            RegisterTable.HOLDING,
            DataType.UINT16,
            unit="enum",
            writable=True,
            minimum=0,
            maximum=3,
        ),
    }
    return RegisterMap(AssetKind.BESS, unit_id, points, crc_address=10, crc_span=(0, 5))


def meter_map(unit_id: int = 3) -> RegisterMap:
    points = {
        "meter.voltage_v": RegisterDef(
            "meter.voltage_v", 0, RegisterTable.INPUT, DataType.FLOAT32, unit="V", minimum=0, maximum=600
        ),
        "meter.current_a": RegisterDef(
            "meter.current_a", 2, RegisterTable.INPUT, DataType.FLOAT32, unit="A", minimum=-5000, maximum=5000
        ),
        "meter.kw": RegisterDef(
            "meter.kw", 4, RegisterTable.INPUT, DataType.FLOAT32, unit="kW", minimum=-5000, maximum=5000
        ),
        "meter.kwh": RegisterDef(
            "meter.kwh", 6, RegisterTable.INPUT, DataType.FLOAT32, unit="kWh", minimum=0, maximum=1_000_000_000
        ),
        "meter.frequency_hz": RegisterDef(
            "meter.frequency_hz", 8, RegisterTable.INPUT, DataType.UINT16, scale=0.01, unit="Hz", minimum=55, maximum=65
        ),
        "meter.power_factor": RegisterDef(
            "meter.power_factor", 9, RegisterTable.INPUT, DataType.INT16, scale=0.001, unit="pu", minimum=-1, maximum=1
        ),
    }
    return RegisterMap(AssetKind.METER, unit_id, points, crc_address=10, crc_span=(0, 10))


def evse_map(unit_id: int = 4) -> RegisterMap:
    points = {
        "evse.state": RegisterDef(
            "evse.state", 0, RegisterTable.INPUT, DataType.UINT16, unit="enum", minimum=0, maximum=8
        ),
        "evse.energy_kwh": RegisterDef(
            "evse.energy_kwh", 1, RegisterTable.INPUT, DataType.FLOAT32, unit="kWh", minimum=0, maximum=1_000_000
        ),
        "evse.current_a": RegisterDef(
            "evse.current_a",
            0,
            RegisterTable.HOLDING,
            DataType.UINT16,
            scale=0.1,
            unit="A",
            writable=True,
            minimum=0,
            maximum=80,
            clamp_key="evse_current_a",
        ),
        "evse.enable": RegisterDef(
            "evse.enable",
            1,
            RegisterTable.HOLDING,
            DataType.UINT16,
            unit="bool",
            writable=True,
            minimum=0,
            maximum=1,
        ),
    }
    return RegisterMap(AssetKind.EVSE, unit_id, points, crc_address=10, crc_span=(0, 3))


def default_maps() -> dict[AssetKind, RegisterMap]:
    return {
        AssetKind.INVERTER: inverter_map(),
        AssetKind.BESS: bess_map(),
        AssetKind.METER: meter_map(),
        AssetKind.EVSE: evse_map(),
    }


def _check_bounds(defn: RegisterDef, value: float) -> None:
    if defn.minimum is not None and value < defn.minimum - 1e-6:
        raise ValidationError(f"{defn.name} value {value} below minimum {defn.minimum}")
    if defn.maximum is not None and value > defn.maximum + 1e-6:
        raise ValidationError(f"{defn.name} value {value} above maximum {defn.maximum}")


def _split(start: int, end: int, max_count: int) -> list[tuple[int, int]]:
    ranges: list[tuple[int, int]] = []
    cursor = start
    while cursor < end:
        count = min(max_count, end - cursor)
        ranges.append((cursor, count))
        cursor += count
    return ranges
