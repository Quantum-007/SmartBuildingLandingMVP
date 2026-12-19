from __future__ import annotations

import pytest

from protocol_gateway.bacnet.adapter import BacnetIpAdapter
from protocol_gateway.bacnet.codec import (
    decode_bvlc_npdu,
    encode_bvlc_npdu,
    encode_read_property,
    encode_unsigned,
    parse_read_property_ack,
)
from protocol_gateway.bacnet.objects import OBJECT_ANALOG_VALUE, PROP_PRESENT_VALUE
from protocol_gateway.exceptions import ProtocolError, ValidationError
from protocol_gateway.hil.simulator import HilSimulator


def test_bvlc_roundtrip() -> None:
    apdu = encode_read_property(OBJECT_ANALOG_VALUE, 1, PROP_PRESENT_VALUE)
    frame = encode_bvlc_npdu(b"\x00\x05\x01\x0c" + apdu)
    decoded, broadcast = decode_bvlc_npdu(frame)
    assert broadcast is False
    assert decoded.endswith(apdu)


def test_bacnet_read_write_and_priority_release(simulator: HilSimulator) -> None:
    device = simulator.bacnet["thermostat"]
    adapter = BacnetIpAdapter(device.host, device.bound_port, device.store)
    adapter.connect()
    try:
        initial = adapter.read("thermostat.zone_setpoint_f")
        assert initial.value == pytest.approx(74.0)
        result = adapter.write("thermostat.zone_setpoint_f", 72.0, priority=8)
        assert result.clamped is False
        assert adapter.read("thermostat.zone_setpoint_f").value == pytest.approx(72.0)

        adapter.write("thermostat.zone_setpoint_f", 71.0, priority=10)
        # Priority 8 still wins over 10.
        assert adapter.read("thermostat.zone_setpoint_f").value == pytest.approx(72.0)

        released = adapter.release("thermostat.zone_setpoint_f", priority=8)
        assert released.released is True
        assert adapter.read("thermostat.zone_setpoint_f").value == pytest.approx(71.0)

        adapter.release("thermostat.zone_setpoint_f", priority=10)
        assert adapter.read("thermostat.zone_setpoint_f").value == pytest.approx(74.0)
    finally:
        adapter.close()


def test_bacnet_safety_clamping(simulator: HilSimulator) -> None:
    device = simulator.bacnet["ahu"]
    adapter = BacnetIpAdapter(device.host, device.bound_port, device.store)
    adapter.connect()
    try:
        result = adapter.write("ahu.supply_air_setpoint_f", 90.0)
        assert result.clamped is True
        assert result.applied == 70.0
        assert adapter.read("ahu.supply_air_setpoint_f").value == pytest.approx(70.0)
        low = adapter.write("ahu.fan_pct", -5.0)
        assert low.applied == 0.0
    finally:
        adapter.close()


def test_bacnet_rejects_invalid_priority(simulator: HilSimulator) -> None:
    device = simulator.bacnet["vav"]
    adapter = BacnetIpAdapter(device.host, device.bound_port, device.store)
    adapter.connect()
    try:
        with pytest.raises(ValidationError):
            adapter.write("vav.damper_pct", 40.0, priority=0)
    finally:
        adapter.close()


def test_bacnet_cov_subscription(simulator: HilSimulator) -> None:
    device = simulator.bacnet["lighting"]
    adapter = BacnetIpAdapter(device.host, device.bound_port, device.store)
    adapter.connect()
    try:
        adapter.subscribe_cov("lighting.lighting_pct", lifetime_s=30)
        adapter.write("lighting.lighting_pct", 55.0)
        device.notify_changes()
        notices = adapter.drain_cov(wait_s=0.5)
        assert notices
        assert notices[0].point_id == "lighting.lighting_pct"
        assert notices[0].value == pytest.approx(55.0)
    finally:
        adapter.close()


def test_bacnet_who_is_heartbeat(simulator: HilSimulator) -> None:
    device = simulator.bacnet["chiller"]
    adapter = BacnetIpAdapter(device.host, device.bound_port, device.store)
    adapter.connect()
    try:
        assert adapter.heartbeat() is True
        assert adapter.read("chiller.chw_setpoint_f").value == pytest.approx(44.0)
    finally:
        adapter.close()


def test_unsigned_codec_and_ack_parser() -> None:
    encoded = encode_unsigned(300)
    assert encoded[0] >> 4 == 2
    with pytest.raises(ProtocolError):
        parse_read_property_ack(b"")
