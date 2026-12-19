"""BACnet object model, property map, and 16-slot priority array."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable

from protocol_gateway.bacnet.codec import (
    encode_character_string,
    encode_enumerated,
    encode_null,
    encode_object_id_app,
    encode_real,
    encode_unsigned,
)
from protocol_gateway.exceptions import ProtocolError, ValidationError

OBJECT_ANALOG_INPUT = 0
OBJECT_ANALOG_OUTPUT = 1
OBJECT_ANALOG_VALUE = 2
OBJECT_BINARY_INPUT = 3
OBJECT_BINARY_OUTPUT = 4
OBJECT_BINARY_VALUE = 5
OBJECT_DEVICE = 8
OBJECT_MULTI_STATE_VALUE = 19

PROP_COV_INCREMENT = 22
PROP_OBJECT_IDENTIFIER = 75
PROP_OBJECT_NAME = 77
PROP_OBJECT_TYPE = 79
PROP_PRESENT_VALUE = 85
PROP_PRIORITY_ARRAY = 87
PROP_RELINQUISH_DEFAULT = 104
PROP_STATUS_FLAGS = 111
PROP_UNITS = 117

UNIT_DEGREES_FAHRENHEIT = 64
UNIT_PERCENT = 98
UNIT_CFM = 84
UNIT_NO_UNITS = 95
UNIT_WATTS = 47

COMMANDABLE_TYPES = {
    OBJECT_ANALOG_OUTPUT,
    OBJECT_ANALOG_VALUE,
    OBJECT_BINARY_OUTPUT,
    OBJECT_BINARY_VALUE,
    OBJECT_MULTI_STATE_VALUE,
}


@dataclass
class PointBinding:
    point_id: str
    object_type: int
    instance: int
    unit: str
    clamp_key: str
    cov_increment: float = 0.1


@dataclass
class BacnetObject:
    object_type: int
    instance: int
    name: str
    units: int = UNIT_NO_UNITS
    relinquish_default: float = 0.0
    cov_increment: float = 0.1
    priority_array: list[float | None] = field(default_factory=lambda: [None] * 16)
    input_value: float = 0.0

    @property
    def commandable(self) -> bool:
        return self.object_type in COMMANDABLE_TYPES

    @property
    def present_value(self) -> float:
        if not self.commandable:
            return self.input_value
        for slot in self.priority_array:
            if slot is not None:
                return float(slot)
        return float(self.relinquish_default)

    def write_present_value(self, value: float | None, priority: int | None) -> None:
        if not self.commandable:
            raise ProtocolError(f"{self.name} is not commandable")
        slot = 16 if priority is None else priority
        if not 1 <= slot <= 16:
            raise ValidationError("BACnet priority must be 1..16")
        self.priority_array[slot - 1] = None if value is None else float(value)

    def encode_property(self, property_id: int, index: int | None = None) -> bytes:
        if property_id == PROP_OBJECT_IDENTIFIER:
            return encode_object_id_app(self.object_type, self.instance)
        if property_id == PROP_OBJECT_NAME:
            return encode_character_string(self.name)
        if property_id == PROP_OBJECT_TYPE:
            return encode_enumerated(self.object_type)
        if property_id == PROP_PRESENT_VALUE:
            return encode_real(self.present_value)
        if property_id == PROP_UNITS:
            return encode_enumerated(self.units)
        if property_id == PROP_RELINQUISH_DEFAULT:
            return encode_real(self.relinquish_default)
        if property_id == PROP_COV_INCREMENT:
            return encode_real(self.cov_increment)
        if property_id == PROP_STATUS_FLAGS:
            return encode_unsigned(0)
        if property_id == PROP_PRIORITY_ARRAY:
            if index is None:
                encoded = b""
                for slot in self.priority_array:
                    encoded += encode_null() if slot is None else encode_real(slot)
                return encoded
            if index == 0:
                return encode_unsigned(16)
            if not 1 <= index <= 16:
                raise ProtocolError("priority-array index out of range")
            slot = self.priority_array[index - 1]
            return encode_null() if slot is None else encode_real(slot)
        raise ProtocolError(f"Unsupported property {property_id} on {self.name}")


class BacnetObjectStore:
    def __init__(self, device_instance: int, device_name: str) -> None:
        self.device_instance = device_instance
        self.device_name = device_name
        self.objects: dict[tuple[int, int], BacnetObject] = {}
        self.bindings: dict[str, PointBinding] = {}
        self.add(
            BacnetObject(
                OBJECT_DEVICE,
                device_instance,
                device_name,
                relinquish_default=0.0,
            )
        )

    def add(self, obj: BacnetObject, binding: PointBinding | None = None) -> None:
        self.objects[(obj.object_type, obj.instance)] = obj
        if binding is not None:
            self.bindings[binding.point_id] = binding

    def get(self, object_type: int, instance: int) -> BacnetObject:
        try:
            return self.objects[(object_type, instance)]
        except KeyError as exc:
            raise ProtocolError(f"Unknown BACnet object {object_type}:{instance}") from exc

    def binding(self, point_id: str) -> PointBinding:
        try:
            return self.bindings[point_id]
        except KeyError as exc:
            raise ValidationError(f"Unknown BACnet point {point_id}") from exc

    def read_point(self, point_id: str) -> float:
        binding = self.binding(point_id)
        return self.get(binding.object_type, binding.instance).present_value

    def write_point(self, point_id: str, value: float | None, priority: int = 8) -> float:
        binding = self.binding(point_id)
        obj = self.get(binding.object_type, binding.instance)
        obj.write_present_value(value, priority)
        return obj.present_value

    def set_input(self, point_id: str, value: float) -> None:
        binding = self.binding(point_id)
        obj = self.get(binding.object_type, binding.instance)
        if obj.commandable:
            obj.relinquish_default = float(value)
        else:
            obj.input_value = float(value)

    def points(self) -> Iterable[PointBinding]:
        return self.bindings.values()


def building_ahu_store(device_instance: int = 1001) -> BacnetObjectStore:
    store = BacnetObjectStore(device_instance, "AHU-1")
    _add_av(store, "ahu.supply_air_setpoint_f", 1, "degF", 55.0, UNIT_DEGREES_FAHRENHEIT)
    _add_av(store, "ahu.fan_pct", 2, "%", 40.0, UNIT_PERCENT)
    _add_ai(store, "ahu.supply_air_temp_f", 1, "degF", 56.2, UNIT_DEGREES_FAHRENHEIT)
    _add_ai(store, "ahu.return_air_temp_f", 2, "degF", 74.0, UNIT_DEGREES_FAHRENHEIT)
    return store


def building_vav_store(device_instance: int = 1002) -> BacnetObjectStore:
    store = BacnetObjectStore(device_instance, "VAV-3-12")
    _add_av(store, "vav.damper_pct", 1, "%", 35.0, UNIT_PERCENT)
    _add_av(store, "vav.airflow_cfm", 2, "cfm", 420.0, UNIT_CFM, cov=5.0)
    _add_ai(store, "vav.zone_temp_f", 1, "degF", 73.4, UNIT_DEGREES_FAHRENHEIT)
    return store


def building_chiller_store(device_instance: int = 1003) -> BacnetObjectStore:
    store = BacnetObjectStore(device_instance, "CH-1")
    _add_av(store, "chiller.chw_setpoint_f", 1, "degF", 44.0, UNIT_DEGREES_FAHRENHEIT)
    _add_ai(store, "chiller.load_pct", 1, "%", 62.0, UNIT_PERCENT)
    _add_ai(store, "chiller.chw_supply_f", 2, "degF", 44.3, UNIT_DEGREES_FAHRENHEIT)
    return store


def building_thermostat_store(device_instance: int = 1004) -> BacnetObjectStore:
    store = BacnetObjectStore(device_instance, "TSTAT-Z3")
    _add_av(store, "thermostat.zone_setpoint_f", 1, "degF", 74.0, UNIT_DEGREES_FAHRENHEIT)
    _add_ai(store, "thermostat.zone_temp_f", 1, "degF", 73.8, UNIT_DEGREES_FAHRENHEIT)
    return store


def building_lighting_store(device_instance: int = 1005) -> BacnetObjectStore:
    store = BacnetObjectStore(device_instance, "LP-2")
    _add_av(store, "lighting.lighting_pct", 1, "%", 90.0, UNIT_PERCENT)
    _add_ai(store, "lighting.power_w", 1, "W", 4200.0, UNIT_WATTS, cov=10.0)
    return store


def _add_av(
    store: BacnetObjectStore,
    point_id: str,
    instance: int,
    unit: str,
    default: float,
    units: int,
    cov: float = 0.1,
) -> None:
    obj = BacnetObject(
        OBJECT_ANALOG_VALUE,
        instance,
        point_id,
        units=units,
        relinquish_default=default,
        cov_increment=cov,
    )
    store.add(
        obj,
        PointBinding(point_id, OBJECT_ANALOG_VALUE, instance, unit, point_id.split(".", 1)[-1], cov),
    )


def _add_ai(
    store: BacnetObjectStore,
    point_id: str,
    instance: int,
    unit: str,
    value: float,
    units: int,
    cov: float = 0.1,
) -> None:
    obj = BacnetObject(
        OBJECT_ANALOG_INPUT,
        instance,
        point_id,
        units=units,
        input_value=value,
        cov_increment=cov,
    )
    store.add(
        obj,
        PointBinding(point_id, OBJECT_ANALOG_INPUT, instance, unit, point_id.split(".", 1)[-1], cov),
    )


def encode_any_property(obj: BacnetObject, property_id: int, index: int | None) -> bytes:
    return obj.encode_property(property_id, index)


def apply_write(obj: BacnetObject, property_id: int, value: Any, priority: int | None, index: int | None) -> None:
    if property_id != PROP_PRESENT_VALUE:
        raise ProtocolError("Only present-value writes are supported")
    if value is None:
        obj.write_present_value(None, priority)
        return
    obj.write_present_value(float(value), priority if priority is not None else 16)
    if index is not None:
        raise ProtocolError("Indexed present-value writes are not used")
