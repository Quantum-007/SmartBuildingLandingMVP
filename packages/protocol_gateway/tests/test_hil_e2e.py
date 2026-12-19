from __future__ import annotations

from datetime import timedelta

import pytest

from protocol_gateway.bacnet.adapter import BacnetIpAdapter
from protocol_gateway.clock import FakeClock
from protocol_gateway.exceptions import FailoverActiveError
from protocol_gateway.gateway import ProtocolGateway
from protocol_gateway.hil.simulator import HilSimulator
from protocol_gateway.modbus.adapter import ModbusTcpAdapter
from protocol_gateway.watchdog.failover import FailoverState


def test_hil_endpoints_are_bound(simulator: HilSimulator) -> None:
    endpoints = simulator.endpoints()
    assert set(endpoints) >= {
        "bacnet.ahu",
        "bacnet.vav",
        "bacnet.chiller",
        "bacnet.thermostat",
        "bacnet.lighting",
        "modbus.inverter",
        "modbus.bess",
        "modbus.meter",
        "modbus.evse",
        "openadr",
        "ieee2030_5",
    }
    assert all(port > 0 for _host, port in endpoints.values())


def test_hil_plant_step_updates_bacnet_and_modbus(simulator: HilSimulator) -> None:
    thermostat = simulator.bacnet["thermostat"]
    adapter = BacnetIpAdapter(thermostat.host, thermostat.bound_port, thermostat.store)
    adapter.connect()
    meter = simulator.modbus["meter"]
    meter_adapter = ModbusTcpAdapter(meter.host, meter.bound_port, meter.register_map)
    meter_adapter.connect()
    try:
        before = adapter.read("thermostat.zone_temp_f").value
        adapter.write("thermostat.zone_setpoint_f", 70.0)
        simulator.step(5.0)
        after = adapter.read("thermostat.zone_temp_f").value
        assert after != before
        assert meter_adapter.read("meter.kw").value != 0
    finally:
        adapter.close()
        meter_adapter.close()


def test_gateway_end_to_end_dr_and_der(simulator: HilSimulator, clock: FakeClock) -> None:
    gateway = ProtocolGateway.from_simulator(simulator)
    gateway.connect()
    try:
        telemetry = gateway.poll()
        assert "thermostat.zone_temp_f" in telemetry
        assert "meter.kw" in telemetry
        simulator.publish_dr_event(start=clock.now(), shed_kw=35.0)
        plans = gateway.apply_openadr_cycle()
        assert plans
        lighting = gateway.bacnet["lighting"].read("lighting.lighting_pct").value
        assert lighting <= 90.0
        dispatch = gateway.apply_der_controls()
        assert dispatch["inv-1"].active_power_w <= 20_000
        written = gateway.write("ahu.fan_pct", 55.0)
        assert written.applied == 55.0
    finally:
        gateway.close()


def test_gateway_failover_blocks_writes_and_applies_fallbacks(
    simulator: HilSimulator, clock: FakeClock
) -> None:
    gateway = ProtocolGateway.from_simulator(simulator)
    gateway.watchdog.heartbeat_timeout = timedelta(seconds=1)
    gateway.watchdog.failover_after_misses = 2
    gateway.connect()
    try:
        gateway.poll()
        simulator.set_offline("ahu", True)
        clock.advance(2)
        gateway.watchdog.observe_heartbeat("ahu", clock.now(), False)
        clock.advance(2)
        snapshot = gateway.watchdog.tick(clock.now())
        assert snapshot.state == FailoverState.FAILOVER
        with pytest.raises(FailoverActiveError):
            gateway.write("lighting.lighting_pct", 40.0)
        gateway.apply_fallbacks()
        lighting = gateway.bacnet["lighting"].read("lighting.lighting_pct").value
        assert lighting == 80.0
        evse = gateway.modbus["evse"].read("evse.current_a").value
        assert evse == 0.0
    finally:
        gateway.close()
        simulator.set_offline("ahu", False)
