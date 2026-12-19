"""Supervisory gateway that binds protocol adapters to the edge watchdog."""

from __future__ import annotations

from dataclasses import dataclass, field

from protocol_gateway.bacnet.adapter import BacnetIpAdapter
from protocol_gateway.clock import Clock, SystemClock
from protocol_gateway.exceptions import FailoverActiveError, ProtocolError, ProtocolTimeoutError
from protocol_gateway.hil.simulator import HilSimulator
from protocol_gateway.ieee2030_5.adapter import Ieee2030_5Adapter
from protocol_gateway.ieee2030_5.models import DerAsset, DispatchResult
from protocol_gateway.modbus.adapter import ModbusTcpAdapter
from protocol_gateway.openadr.models import VenIdentity
from protocol_gateway.openadr.translator import LoadShedPlan
from protocol_gateway.openadr.ven import OpenAdrVenClient
from protocol_gateway.safety import clamp_named
from protocol_gateway.types import TelemetryPoint, WriteResult
from protocol_gateway.watchdog.failover import EdgeWatchdog, FailoverState, WatchdogSnapshot


BACNET_POINTS = (
    "ahu.supply_air_setpoint_f",
    "ahu.fan_pct",
    "ahu.supply_air_temp_f",
    "vav.damper_pct",
    "vav.zone_temp_f",
    "chiller.chw_setpoint_f",
    "chiller.load_pct",
    "thermostat.zone_setpoint_f",
    "thermostat.zone_temp_f",
    "lighting.lighting_pct",
    "lighting.power_w",
)

MODBUS_POINTS = {
    "inverter": ("inverter.ac_power_w", "inverter.ac_voltage_v", "inverter.frequency_hz", "inverter.export_w"),
    "bess": ("bess.soc_pct", "bess.voltage_v", "bess.temp_c", "bess.power_w"),
    "meter": ("meter.voltage_v", "meter.kw", "meter.kwh", "meter.frequency_hz"),
    "evse": ("evse.state", "evse.energy_kwh", "evse.current_a"),
}


@dataclass
class GatewaySnapshot:
    telemetry: dict[str, TelemetryPoint]
    watchdog: WatchdogSnapshot
    dr_plans: list[LoadShedPlan]
    der_dispatch: dict[str, DispatchResult]


@dataclass
class ProtocolGateway:
    bacnet: dict[str, BacnetIpAdapter]
    modbus: dict[str, ModbusTcpAdapter]
    openadr: OpenAdrVenClient
    ieee2030_5: Ieee2030_5Adapter
    watchdog: EdgeWatchdog = field(default_factory=EdgeWatchdog)
    clock: Clock = field(default_factory=SystemClock)

    @classmethod
    def from_simulator(cls, simulator: HilSimulator) -> "ProtocolGateway":
        clock = simulator.clock
        bacnet = {
            name: BacnetIpAdapter(device.host, device.bound_port, device.store, clock=clock)
            for name, device in simulator.bacnet.items()
        }
        modbus = {
            name: ModbusTcpAdapter(device.host, device.bound_port, device.register_map, clock=clock)
            for name, device in simulator.modbus.items()
        }
        openadr = OpenAdrVenClient(
            simulator.vtn.base_url,
            VenIdentity("ven-md-001", "Baltimore Neighborhood VEN", simulator.utility),
            clock=clock,
        )
        assets = {
            "inv-1": DerAsset("inv-1", 25_000.0, 15_000.0, 20_000.0, measured_w=18_000.0, measured_v_pu=1.01),
            "inv-2": DerAsset("inv-2", 25_000.0, 15_000.0, 20_000.0, measured_w=16_500.0, measured_v_pu=1.01),
            "inv-3": DerAsset("inv-3", 25_000.0, 15_000.0, 20_000.0, measured_w=17_250.0, measured_v_pu=1.01),
        }
        ieee = Ieee2030_5Adapter(simulator.sep.base_url, assets, clock=clock)
        watchdog = EdgeWatchdog()
        now = clock.now()
        for name in list(bacnet) + list(modbus) + ["openadr", "ieee2030_5"]:
            watchdog.register(name, now)
        watchdog.detector.dynamic_points.update(
            {"thermostat.zone_temp_f", "meter.kw", "inverter.ac_power_w"}
        )
        watchdog.detector.ranges.update(
            {
                "thermostat.zone_temp_f": (50.0, 95.0),
                "meter.kw": (-500.0, 500.0),
                "bess.soc_pct": (0.0, 100.0),
            }
        )
        return cls(bacnet, modbus, openadr, ieee, watchdog, clock)

    def connect(self) -> None:
        for adapter in self.bacnet.values():
            adapter.connect()
        for adapter in self.modbus.values():
            adapter.connect()
        self.openadr.connect()
        self.ieee2030_5.connect()

    def close(self) -> None:
        for adapter in self.bacnet.values():
            adapter.close()
        for adapter in self.modbus.values():
            adapter.close()
        self.openadr.close()
        self.ieee2030_5.close()

    def poll(self) -> dict[str, TelemetryPoint]:
        now = self.clock.now()
        telemetry: dict[str, TelemetryPoint] = {}
        for name, adapter in self.bacnet.items():
            alive = adapter.heartbeat()
            self.watchdog.observe_heartbeat(name, now, alive)
            if not alive:
                continue
            for point_id in BACNET_POINTS:
                if point_id.split(".", 1)[0] not in {name, _alias(name)} and not point_id.startswith(_prefix(name)):
                    continue
                if not _owns_bacnet(name, point_id):
                    continue
                telemetry[point_id] = self.watchdog.observe_telemetry(adapter.read(point_id))
        for name, adapter in self.modbus.items():
            alive = adapter.heartbeat()
            self.watchdog.observe_heartbeat(name, now, alive)
            if not alive:
                continue
            for point in adapter.read_many(MODBUS_POINTS[name]):
                telemetry[point.point_id] = self.watchdog.observe_telemetry(point)
        self.watchdog.observe_heartbeat("openadr", now, self.openadr.heartbeat())
        self.watchdog.observe_heartbeat("ieee2030_5", now, self.ieee2030_5.heartbeat())
        return telemetry

    def write(self, point_id: str, value: float, **kwargs: object) -> WriteResult:
        snapshot = self.watchdog.tick(self.clock.now())
        if snapshot.state == FailoverState.FAILOVER:
            raise FailoverActiveError("Gateway is in failover; supervisory writes are blocked")
        applied, _ = clamp_named(point_id, value)
        adapter = self._adapter_for(point_id)
        return adapter.write(point_id, applied, **kwargs)

    def apply_openadr_cycle(self) -> list[LoadShedPlan]:
        self.openadr.poll_events()
        plans = self.openadr.tick()
        if self.watchdog.state == FailoverState.FAILOVER:
            return plans
        for plan in plans:
            self._apply_plan(plan)
        return plans

    def apply_der_controls(self) -> dict[str, DispatchResult]:
        for asset in self.ieee2030_5.assets.values():
            asset.measured_v_pu = 1.01
            asset.measured_hz = 60.01
        dispatch = self.ieee2030_5.apply_controls()
        if self.watchdog.state != FailoverState.FAILOVER and "inverter" in self.modbus:
            # Drive the HIL inverter export limit from the primary DER.
            primary = dispatch.get("inv-1")
            if primary is not None:
                self.modbus["inverter"].write("inverter.export_w", primary.active_power_w)
                self.modbus["inverter"].write("inverter.var", primary.reactive_power_var)
        return dispatch

    def tick(self) -> GatewaySnapshot:
        telemetry = self.poll()
        watchdog = self.watchdog.tick(self.clock.now())
        if watchdog.state == FailoverState.FAILOVER:
            self.apply_fallbacks(watchdog.fallbacks)
        plans = self.apply_openadr_cycle() if watchdog.state != FailoverState.FAILOVER else []
        dispatch = self.apply_der_controls() if watchdog.state != FailoverState.FAILOVER else {}
        return GatewaySnapshot(telemetry, watchdog, plans, dispatch)

    def apply_fallbacks(self, fallbacks: dict[str, float] | None = None) -> list[WriteResult]:
        values = fallbacks or self.watchdog.fallback_setpoints()
        results: list[WriteResult] = []
        mapping = {
            "thermostat.zone_setpoint_f": values.get("thermostat.zone_setpoint_f", values["zone_setpoint_f"]),
            "ahu.supply_air_setpoint_f": values.get("ahu.supply_air_setpoint_f", values["supply_air_setpoint_f"]),
            "lighting.lighting_pct": values.get("lighting.lighting_pct", values["lighting_pct"]),
            "inverter.export_w": values.get("inverter.export_w", values["inverter_export_w"]),
            "bess.power_w": values.get("bess.power_w", values["bess_power_w"]),
            "evse.current_a": values.get("evse.current_a", values["evse_current_a"]),
        }
        for point_id, value in mapping.items():
            adapter = self._adapter_for(point_id)
            try:
                results.append(adapter.write(point_id, value))
            except (ProtocolError, ProtocolTimeoutError, OSError):
                continue
        return results

    def _apply_plan(self, plan: LoadShedPlan) -> None:
        self.bacnet["lighting"].write("lighting.lighting_pct", plan.lighting_pct)
        self.bacnet["thermostat"].write("thermostat.zone_setpoint_f", plan.zone_setpoint_f)
        self.modbus["evse"].write("evse.current_a", plan.evse_current_a)
        self.modbus["bess"].write("bess.power_w", plan.bess_power_w)
        self.modbus["inverter"].write("inverter.export_w", plan.inverter_export_w)

    def _adapter_for(self, point_id: str):
        prefix = point_id.split(".", 1)[0]
        bacnet_map = {
            "ahu": "ahu",
            "vav": "vav",
            "chiller": "chiller",
            "thermostat": "thermostat",
            "lighting": "lighting",
        }
        if prefix in bacnet_map:
            return self.bacnet[bacnet_map[prefix]]
        if prefix in self.modbus:
            return self.modbus[prefix]
        raise KeyError(point_id)


def _prefix(name: str) -> str:
    return name + "."


def _alias(name: str) -> str:
    return name


def _owns_bacnet(name: str, point_id: str) -> bool:
    return point_id.startswith(name + ".")
