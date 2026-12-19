"""Hardware-in-the-loop simulator exposing every gateway protocol on localhost."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta

from protocol_gateway.bacnet.objects import (
    building_ahu_store,
    building_chiller_store,
    building_lighting_store,
    building_thermostat_store,
    building_vav_store,
)
from protocol_gateway.bacnet.server import BacnetHilDevice
from protocol_gateway.clock import Clock, FakeClock
from protocol_gateway.hil.plant import NeighborhoodPlant
from protocol_gateway.ieee2030_5.curves import default_freq_watt_curve, default_volt_var_curve
from protocol_gateway.ieee2030_5.models import DerControl, DerControlMode
from protocol_gateway.ieee2030_5.server import Ieee2030_5HilServer
from protocol_gateway.modbus.registers import bess_map, evse_map, inverter_map, meter_map
from protocol_gateway.modbus.server import ModbusHilDevice
from protocol_gateway.openadr.models import DrEvent, EventSignal, EventStatus, SignalType
from protocol_gateway.openadr.vtn import OpenAdrHilVtn
from protocol_gateway.types import UTILITY_MARKET_CONTEXT, MarylandUtility


@dataclass
class HilSimulator:
    seed: int = 7
    clock: Clock = field(default_factory=FakeClock)
    utility: MarylandUtility = MarylandUtility.PEPCO
    plant: NeighborhoodPlant = field(init=False)
    bacnet: dict[str, BacnetHilDevice] = field(default_factory=dict, init=False)
    modbus: dict[str, ModbusHilDevice] = field(default_factory=dict, init=False)
    vtn: OpenAdrHilVtn = field(init=False)
    sep: Ieee2030_5HilServer = field(init=False)
    started: bool = False

    def __post_init__(self) -> None:
        self.plant = NeighborhoodPlant(seed=self.seed)
        self.bacnet = {
            "ahu": BacnetHilDevice(building_ahu_store()),
            "vav": BacnetHilDevice(building_vav_store()),
            "chiller": BacnetHilDevice(building_chiller_store()),
            "thermostat": BacnetHilDevice(building_thermostat_store()),
            "lighting": BacnetHilDevice(building_lighting_store()),
        }
        self.modbus = {
            "inverter": ModbusHilDevice(inverter_map(1)),
            "bess": ModbusHilDevice(bess_map(2)),
            "meter": ModbusHilDevice(meter_map(3)),
            "evse": ModbusHilDevice(evse_map(4)),
        }
        self.vtn = OpenAdrHilVtn()
        self.sep = Ieee2030_5HilServer()

    def start(self) -> None:
        if self.started:
            return
        self._seed_devices()
        for device in self.bacnet.values():
            device.start()
        for device in self.modbus.values():
            device.start()
        self.vtn.start()
        self.sep.start()
        self.publish_default_der_program()
        self.started = True

    def stop(self) -> None:
        for device in self.bacnet.values():
            device.stop()
        for device in self.modbus.values():
            device.stop()
        self.vtn.stop()
        self.sep.stop()
        self.started = False

    def step(self, dt_s: float = 1.0) -> None:
        lighting = self.bacnet["lighting"].store.read_point("lighting.lighting_pct")
        zone_sp = self.bacnet["thermostat"].store.read_point("thermostat.zone_setpoint_f")
        supply_sp = self.bacnet["ahu"].store.read_point("ahu.supply_air_setpoint_f")
        evse_a = self.modbus["evse"].get_point("evse.current_a")
        bess_w = self.modbus["bess"].get_point("bess.power_w")
        export = self.modbus["inverter"].get_point("inverter.export_w")
        self.plant.step(
            dt_s,
            zone_setpoint_f=zone_sp,
            supply_setpoint_f=supply_sp,
            lighting_pct=lighting,
            evse_current_a=evse_a,
            bess_power_w=bess_w,
            inverter_export_w=(export, export * 0.9, export * 0.95),
        )
        self._seed_devices()
        for device in self.bacnet.values():
            device.notify_changes()
        if hasattr(self.clock, "advance"):
            self.clock.advance(dt_s)  # type: ignore[attr-defined]

    def publish_dr_event(
        self,
        *,
        event_id: str = "PEPCO-DR-1001",
        shed_kw: float = 40.0,
        status: EventStatus = EventStatus.FAR,
        start: datetime | None = None,
        duration: timedelta = timedelta(hours=2),
        utility: MarylandUtility | None = None,
    ) -> DrEvent:
        utility = utility or self.utility
        start = start or (self.clock.now() + timedelta(minutes=15))
        event = DrEvent(
            event_id=event_id,
            modification_number=0,
            market_context=UTILITY_MARKET_CONTEXT[utility],
            status=status,
            start=start,
            duration=duration,
            signals=(
                EventSignal(
                    signal_id=f"{event_id}-sig",
                    signal_name="LOAD_DISPATCH",
                    signal_type=SignalType.DELTA,
                    current_value=shed_kw,
                ),
            ),
            utility=utility,
        )
        self.vtn.publish(event)
        return event

    def publish_default_der_program(self, export_limit_w: float = 20_000.0) -> None:
        self.sep.replace_controls(
            [
                DerControl("lim-1", "inv-1", DerControlMode.MAX_LIM_W, value=export_limit_w, primacy=1),
                DerControl("vv-1", "inv-1", DerControlMode.VOLT_VAR, curve=default_volt_var_curve(), primacy=2),
                DerControl("fw-1", "inv-1", DerControlMode.FREQ_WATT, curve=default_freq_watt_curve(), primacy=3),
                DerControl("fleet-lim", "fleet", DerControlMode.MAX_LIM_W, value=50_000.0, primacy=0),
            ]
        )

    def set_offline(self, name: str, offline: bool = True) -> None:
        if name in self.bacnet:
            self.bacnet[name].online = not offline
        elif name in self.modbus:
            self.modbus[name].online = not offline
        else:
            raise KeyError(name)

    def endpoints(self) -> dict[str, tuple[str, int]]:
        mapping: dict[str, tuple[str, int]] = {}
        for name, device in self.bacnet.items():
            mapping[f"bacnet.{name}"] = (device.host, device.bound_port)
        for name, device in self.modbus.items():
            mapping[f"modbus.{name}"] = (device.host, device.bound_port)
        mapping["openadr"] = (self.vtn.host, self.vtn.bound_port)
        mapping["ieee2030_5"] = (self.sep.host, self.sep.bound_port)
        return mapping

    def _seed_devices(self) -> None:
        plant = self.plant
        self.bacnet["ahu"].store.set_input("ahu.supply_air_temp_f", plant.supply_air_f)
        self.bacnet["ahu"].store.set_input("ahu.return_air_temp_f", plant.return_air_f)
        self.bacnet["vav"].store.set_input("vav.zone_temp_f", plant.zone_temp_f)
        self.bacnet["chiller"].store.set_input("chiller.chw_supply_f", plant.chw_supply_f)
        self.bacnet["thermostat"].store.set_input("thermostat.zone_temp_f", plant.zone_temp_f)
        self.bacnet["lighting"].store.set_input("lighting.power_w", plant.lighting_w)

        inv = self.modbus["inverter"]
        inv.set_point("inverter.ac_power_w", plant.inverter_w[0])
        inv.set_point("inverter.ac_voltage_v", plant.voltage_pu * 277.0)
        inv.set_point("inverter.frequency_hz", plant.frequency_hz)
        inv.set_point("inverter.status", 1)
        if inv.get_point("inverter.export_w") == 0:
            inv.set_point("inverter.export_w", 20_000.0)
            inv.set_point("inverter.var", 0.0)
            inv.set_point("inverter.enable", 1)

        bess = self.modbus["bess"]
        bess.set_point("bess.soc_pct", plant.bess_soc_pct)
        bess.set_point("bess.voltage_v", 780.0)
        bess.set_point("bess.current_a", plant.bess_power_w / 780.0 if plant.bess_power_w else 0.0)
        bess.set_point("bess.temp_c", 27.5)
        bess.set_point("bess.soh_pct", 96.0)
        if bess.holding[0] == 0 and bess.holding[1] == 0:
            bess.set_point("bess.power_w", 0.0)
            bess.set_point("bess.mode", 0)

        meter = self.modbus["meter"]
        meter.set_point("meter.voltage_v", plant.voltage_pu * 277.0)
        meter.set_point("meter.current_a", abs(plant.meter_kw) * 1000.0 / 277.0)
        meter.set_point("meter.kw", plant.meter_kw)
        meter.set_point("meter.kwh", 125_430.2)
        meter.set_point("meter.frequency_hz", plant.frequency_hz)
        meter.set_point("meter.power_factor", 0.98)

        evse = self.modbus["evse"]
        evse.set_point("evse.state", 2)
        evse.set_point("evse.energy_kwh", plant.evse_energy_kwh)
        if evse.get_point("evse.current_a") == 0:
            evse.set_point("evse.current_a", plant.evse_current_a)
            evse.set_point("evse.enable", 1)
