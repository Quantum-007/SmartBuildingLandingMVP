from __future__ import annotations

import pytest

from protocol_gateway.exceptions import ValidationError
from protocol_gateway.hil.simulator import HilSimulator
from protocol_gateway.modbus.adapter import ModbusTcpAdapter
from protocol_gateway.modbus.codec import append_crc, crc16_modbus, validate_crc
from protocol_gateway.modbus.registers import coalesce_ranges, decode_point, encode_point, meter_map


def test_crc16_known_vector() -> None:
    # Classic MODBUS CRC of 01 03 00 00 00 0A is 0xCDC5, stored little-endian C5 CD.
    frame = append_crc(bytes.fromhex("01030000000A"))
    assert frame[-2:] == bytes.fromhex("C5CD")
    validate_crc(frame)
    broken = frame[:-1] + bytes([frame[-1] ^ 0xFF])
    with pytest.raises(ValidationError):
        validate_crc(broken)
    assert crc16_modbus(bytes.fromhex("01030000000A")) == 0xCDC5


def test_register_scaling_and_bounds() -> None:
    mapping = meter_map()
    voltage = mapping.point("meter.voltage_v")
    encoded = encode_point(voltage, 277.4)
    assert decode_point(voltage, encoded) == pytest.approx(277.4, rel=1e-5)
    with pytest.raises(ValidationError):
        encode_point(voltage, 900.0)


def test_read_batching_coalesces_contiguous_registers() -> None:
    ranges = coalesce_ranges([(0, 2), (2, 2), (4, 2), (8, 1)])
    assert ranges[0] == (0, 6)
    assert (8, 1) in ranges


def test_modbus_inverter_read_write_and_crc(simulator: HilSimulator) -> None:
    device = simulator.modbus["inverter"]
    adapter = ModbusTcpAdapter(device.host, device.bound_port, device.register_map)
    adapter.connect()
    try:
        power = adapter.read("inverter.ac_power_w")
        assert power.value == pytest.approx(18000.0, rel=1e-4)
        points = adapter.read_many(
            ["inverter.ac_power_w", "inverter.ac_voltage_v", "inverter.frequency_hz"]
        )
        assert len(points) == 3
        result = adapter.write("inverter.export_w", 12_500.0)
        assert result.applied == pytest.approx(12_500.0)
        assert adapter.read("inverter.export_w").value == pytest.approx(12_500.0, rel=1e-4)
        clamped = adapter.write("inverter.export_w", 999_999.0)
        assert clamped.clamped is True
        assert clamped.applied == 250_000.0
    finally:
        adapter.close()


def test_modbus_bess_meter_evse(simulator: HilSimulator) -> None:
    bess = simulator.modbus["bess"]
    meter = simulator.modbus["meter"]
    evse = simulator.modbus["evse"]
    bess_adapter = ModbusTcpAdapter(bess.host, bess.bound_port, bess.register_map)
    meter_adapter = ModbusTcpAdapter(meter.host, meter.bound_port, meter.register_map)
    evse_adapter = ModbusTcpAdapter(evse.host, evse.bound_port, evse.register_map)
    bess_adapter.connect()
    meter_adapter.connect()
    evse_adapter.connect()
    try:
        assert 5.0 <= bess_adapter.read("bess.soc_pct").value <= 95.0
        written = bess_adapter.write_many([("bess.power_w", 25_000.0), ("bess.mode", 1)])
        assert written[0].applied == pytest.approx(25_000.0)
        assert meter_adapter.read("meter.kwh").value > 0
        evse_adapter.write("evse.current_a", 16.0)
        assert evse_adapter.read("evse.current_a").value == pytest.approx(16.0)
        with pytest.raises(ValidationError):
            meter_adapter.write("meter.kw", 10.0)
    finally:
        bess_adapter.close()
        meter_adapter.close()
        evse_adapter.close()


def test_modbus_crc_mismatch_is_detected(simulator: HilSimulator) -> None:
    device = simulator.modbus["meter"]
    device.inputs[device.register_map.crc_address] ^= 0x00FF
    adapter = ModbusTcpAdapter(device.host, device.bound_port, device.register_map)
    adapter.connect()
    try:
        with pytest.raises(ValidationError):
            adapter.read("meter.kw")
    finally:
        adapter.close()
        device.refresh_crc()
