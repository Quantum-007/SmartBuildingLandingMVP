# Protocol Gateway

Standalone Python package that connects smart-building field devices and Maryland neighborhood distributed energy resources (DER) to a supervisory controller.

The package is self-contained under `packages/protocol_gateway/` and does not depend on the landing-page application.

## Protocols

| Adapter | Role | Typical assets |
| --- | --- | --- |
| BACnet/IP | Building automation | AHUs, VAV boxes, chillers, zone thermostats, lighting panels |
| Modbus TCP | Power electronics and metering | Smart inverters, BESS BMS, revenue-grade meters, EVSE |
| OpenADR 2.0b VEN | Utility demand response | Pepco, BGE, and PJM event handling |
| IEEE 2030.5 (SEP 2.0) | DER interconnection control | Export limits, volt-VAR, freq-watt, fleet dispatch |

Each adapter implements a shared typed interface, talks a real wire protocol, and can be exercised against the included hardware-in-the-loop (HIL) simulator.

## Safety and edge resilience

- Setpoint writes are clamped to equipment-safe ranges before they leave the gateway.
- BACnet writes use the 16-slot priority array and support explicit relinquish.
- Modbus maps apply scaling, bounds checks, CRC coverage, and contiguous read/write batching.
- OpenADR events are schema-validated and driven through an opt-in / opt-out lifecycle.
- IEEE 2030.5 curves are interpolated and enforced on every inverter dispatch.
- The edge watchdog quarantines stale telemetry, detects stuck or drifting sensors, and fails over to conservative fallback setpoints.

## Layout

```
packages/protocol_gateway/
  pyproject.toml
  src/protocol_gateway/
    bacnet/          BACnet/IP codec, adapter, HIL device
    modbus/          Modbus TCP codec, register maps, adapter, HIL device
    openadr/         OpenADR 2.0b VEN, VTN HIL, DR state machine
    ieee2030_5/      SEP 2.0 curves, adapter, HIL server
    hil/             Deterministic neighborhood plant simulator
    watchdog/        Failover state machine and anomaly detection
    gateway.py       Supervisory orchestration
  tests/             pytest suite
```

## Install and test

```bash
cd packages/protocol_gateway
python3 -m pip install -e ".[dev]"
python3 -m pytest
```

The HIL simulator binds BACnet/IP, Modbus TCP, OpenADR, and IEEE 2030.5 endpoints on localhost ephemeral ports, so the full suite runs without physical hardware.

## Usage sketch

```python
from protocol_gateway.hil.simulator import HilSimulator
from protocol_gateway.gateway import ProtocolGateway

sim = HilSimulator(seed=7)
sim.start()
try:
    gateway = ProtocolGateway.from_simulator(sim)
    gateway.connect()
    snapshot = gateway.poll()
    gateway.apply_openadr_cycle()
    gateway.apply_der_controls()
finally:
    sim.stop()
```
