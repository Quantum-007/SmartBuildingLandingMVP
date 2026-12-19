"""Live wiring of the four engineering packages into the Flask API."""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import os
import sys
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
for _pkg in ("feeder_twin", "mpc_optimizer", "telemetry_stream", "protocol_gateway"):
    _src = REPO_ROOT / "packages" / _pkg / "src"
    if _src.is_dir() and str(_src) not in sys.path:
        sys.path.insert(0, str(_src))

from feeder_twin.constants import ANSI_V_MAX_PU, ANSI_V_MIN_PU, HOTSPOT_NORMAL_C, V_BASE_KV
from feeder_twin.islanding import evaluate_island
from feeder_twin.loads import snapshot_loads
from feeder_twin.simulator import FeederTwin
from feeder_twin.thermal import TransformerThermalModel
from feeder_twin.types import NodeKind, Season
from feeder_twin.weather import generate_weather
from mpc_optimizer.flask_adapter import benchmark_from_request, dispatch_from_request
from mpc_optimizer.mpc import RecedingHorizonMPC
from mpc_optimizer.scenarios import build_scenario
from protocol_gateway.gateway import ProtocolGateway
from protocol_gateway.hil.simulator import HilSimulator
from protocol_gateway.openadr.models import EventStatus
from protocol_gateway.safety import clamp_named
from protocol_gateway.types import MarylandUtility
from telemetry_stream.bus import EventBus
from telemetry_stream.schemas import BuildingSensorFrame, InverterStatusFrame, MicrogridMeterFrame


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _json_safe(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(v) for v in value]
    if hasattr(value, "item") and callable(value.item):
        try:
            return value.item()
        except Exception:
            pass
    if hasattr(value, "value") and not isinstance(value, (str, bytes)):
        try:
            return value.value
        except Exception:
            pass
    if isinstance(value, datetime):
        return value.isoformat()
    return value


class PlatformRuntime:
    """Process-wide closed-loop runtime for feeder, MPC, gateway, and telemetry."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self.twin = FeederTwin()
        self.thermal = TransformerThermalModel(rating_kva=2000.0)
        self.thermal.reset(32.0, 0.45)
        self.bus = EventBus(ring_buffer_size=4096, subscriber_queue_size=256)
        self.simulator: HilSimulator | None = None
        self.gateway: ProtocolGateway | None = None
        self.tick_count = 0
        self.last_step: dict[str, Any] | None = None
        self._started = False

    def start(self) -> None:
        with self._lock:
            if self._started:
                return
            simulator = HilSimulator(seed=7)
            simulator.start()
            gateway = ProtocolGateway.from_simulator(simulator)
            gateway.connect()
            self.simulator = simulator
            self.gateway = gateway
            self._started = True

    def stop(self) -> None:
        with self._lock:
            if self.gateway is not None:
                try:
                    self.gateway.close()
                except Exception:
                    pass
            if self.simulator is not None:
                try:
                    self.simulator.stop()
                except Exception:
                    pass
            self.gateway = None
            self.simulator = None
            self._started = False

    def ensure_started(self) -> tuple[HilSimulator, ProtocolGateway]:
        self.start()
        assert self.simulator is not None and self.gateway is not None
        return self.simulator, self.gateway

    def mpc_optimize(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        body = dispatch_from_request(payload or {"scenario": "summer_heatwave", "utility": "pepco", "hours": 24})
        body["success"] = bool(body.get("success", True))
        return body

    def mpc_benchmark(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        data = dict(payload or {})
        data.setdefault("scenario", "summer_heatwave")
        data.setdefault("utility", "pepco")
        data.setdefault("hours", 24)
        return benchmark_from_request(data)

    def feeder_solve(self, solver: str = "distflow", hour: int = 14) -> dict[str, Any]:
        weather = generate_weather(Season.SUMMER_HEATWAVE, hours=24, seed=7)[hour % 24]
        snap = snapshot_loads(self.twin.network, weather)
        loaded = self.twin.network.with_injections(snap.p_kw, snap.q_kvar)
        result = FeederTwin(loaded).solve(solver=solver)
        building = next(b for b in loaded.buses if b.kind is NodeKind.SMART_BUILDING)
        kva = (snap.p_kw[building.idx] ** 2 + snap.q_kvar[building.idx] ** 2) ** 0.5
        thermal = self.thermal.step(1.0, abs(kva), weather.temp_c)
        customer_nodes = []
        for bus in result.buses:
            net_bus = loaded.bus(bus.bus_id)
            if net_bus.kind in {NodeKind.SUBSTATION, NodeKind.FEEDER}:
                continue
            customer_nodes.append({
                "bus_id": bus.bus_id,
                "name": bus.name,
                "kind": net_bus.kind.value,
                "v_pu": bus.v_pu,
                "p_net_kw": bus.p_net_kw,
                "ansi_violation": bus.ansi_violation,
                "energized": bus.energized,
            })
        return {
            "v_base_kv": V_BASE_KV,
            "solver": result.solver,
            "converged": result.converged,
            "iterations": result.iterations,
            "hour": weather.hour,
            "temp_c": weather.temp_c,
            "customer_nodes": len(customer_nodes),
            "ansi_c84_1": {"min_pu": ANSI_V_MIN_PU, "max_pu": ANSI_V_MAX_PU},
            "min_v_pu": result.min_v_pu,
            "max_v_pu": result.max_v_pu,
            "ansi_violation_buses": result.ansi_violation_buses,
            "total_loss_kw": result.total_loss_kw,
            "slack_p_kw": result.slack_p_kw,
            "reverse_power_flow": result.reverse_power_flow,
            "nodes": customer_nodes,
            "transformer": {
                "rating_kva": building.transformer_kva,
                "load_kva": abs(kva),
                "top_oil_c": thermal.top_oil_c,
                "hot_spot_c": thermal.hot_spot_c,
                "load_factor": thermal.load_factor,
                "overload": thermal.overload,
                "hotspot_alarm": thermal.hotspot_alarm,
                "ieee_c57_91_limit_c": HOTSPOT_NORMAL_C,
            },
        }

    def feeder_island(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        data = payload or {}
        hour = int(data.get("hour", 14))
        available_kw = float(data.get("available_kw", 1750.0))
        weather = generate_weather(Season.SUMMER_HEATWAVE, hours=24, seed=7)[hour % 24]
        snap = snapshot_loads(self.twin.network, weather, building_battery_kw=0.0)
        loaded = self.twin.network.with_injections(snap.p_kw, snap.q_kvar)
        report = evaluate_island(loaded, snap, available_kw=available_kw)
        return {
            "hour": weather.hour,
            "available_kw": available_kw,
            "feasible": report.feasible,
            "black_start_ok": report.black_start_ok,
            "served_buses": report.served_buses,
            "unserved_buses": report.unserved_buses,
            "reserve_kw": report.reserve_kw,
            "frequency_hz": report.frequency_hz,
            "min_v_pu": report.min_v_pu,
            "notes": report.notes,
        }

    def feeder_resilience(self, trials: int = 8, hours: int = 24, seed: int = 42) -> dict[str, Any]:
        report = self.twin.resilience(trials=trials, hours=hours, seed=seed)
        payload = report.to_dict()
        payload.pop("trial_records", None)
        return payload

    def gateway_status(self) -> dict[str, Any]:
        simulator, gateway = self.ensure_started()
        snapshot = gateway.tick()
        telemetry = {
            point_id: {
                "value": point.value,
                "unit": point.unit,
                "quality": point.quality.value,
                "source": point.source.value,
                "timestamp": point.timestamp.isoformat(),
            }
            for point_id, point in snapshot.telemetry.items()
        }
        endpoints = {
            name: {"host": host, "port": port}
            for name, (host, port) in simulator.endpoints().items()
        }
        protocols = {
            "bacnet_ip": all(adapter.heartbeat() for adapter in gateway.bacnet.values()),
            "modbus_tcp": all(adapter.heartbeat() for adapter in gateway.modbus.values()),
            "openadr_2_0b": gateway.openadr.heartbeat(),
            "ieee_2030_5": gateway.ieee2030_5.heartbeat(),
        }
        return {
            "hil_started": simulator.started,
            "protocols": protocols,
            "watchdog": {
                "state": snapshot.watchdog.state.value,
                "missed_heartbeats": snapshot.watchdog.missed_heartbeats,
                "quarantined": list(snapshot.watchdog.quarantined),
                "fallbacks": snapshot.watchdog.fallbacks,
            },
            "telemetry": telemetry,
            "endpoints": endpoints,
            "dr_plans": [
                {
                    "event_id": plan.event_id,
                    "target_kw": plan.target_kw,
                    "estimated_shed_kw": plan.estimated_shed_kw,
                    "lighting_pct": plan.lighting_pct,
                    "zone_setpoint_f": plan.zone_setpoint_f,
                    "bess_power_w": plan.bess_power_w,
                    "inverter_export_w": plan.inverter_export_w,
                }
                for plan in snapshot.dr_plans
            ],
        }

    def gateway_dispatch(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        data = payload or {}
        _, gateway = self.ensure_started()
        commands = data.get("commands")
        if commands is None:
            point_id = str(data.get("point_id", "bess.power_w"))
            value = float(data.get("value", 0.0))
            commands = [{"point_id": point_id, "value": value}]
        results = []
        for command in commands:
            point_id = str(command["point_id"])
            requested = float(command["value"])
            _, clamped = clamp_named(point_id, requested)
            write = gateway.write(point_id, requested)
            results.append({
                "point_id": write.point_id,
                "requested": requested,
                "applied": write.applied,
                "clamped": bool(clamped or write.clamped or write.applied != requested),
                "message": write.message,
            })
        return {"success": True, "results": results, "watchdog": gateway.watchdog.state.value}

    def gateway_openadr_event(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        data = payload or {}
        simulator, gateway = self.ensure_started()
        event = simulator.publish_dr_event(
            event_id=str(data.get("event_id", "PEPCO-DR-1001")),
            shed_kw=float(data.get("shed_kw", 40.0)),
            status=EventStatus.ACTIVE if data.get("active", True) else EventStatus.FAR,
            start=simulator.clock.now(),
            utility=MarylandUtility.PEPCO,
        )
        plans = gateway.apply_openadr_cycle()
        return {
            "event": {
                "event_id": event.event_id,
                "status": event.status.value,
                "shed_kw": event.shed_kw(),
                "utility": event.utility.value if event.utility else "pepco",
                "market_context": event.market_context,
            },
            "plans": [
                {
                    "event_id": plan.event_id,
                    "target_kw": plan.target_kw,
                    "estimated_shed_kw": plan.estimated_shed_kw,
                    "lighting_pct": plan.lighting_pct,
                    "zone_setpoint_f": plan.zone_setpoint_f,
                    "evse_current_a": plan.evse_current_a,
                    "bess_power_w": plan.bess_power_w,
                    "inverter_export_w": plan.inverter_export_w,
                }
                for plan in plans
            ],
        }

    def _publish_frames(self, frames: list[Any]) -> list[dict[str, Any]]:
        published: list[dict[str, Any]] = []

        async def _run() -> None:
            for frame in frames:
                event = await self.bus.publish(frame)
                published.append(event.to_wire())

        try:
            asyncio.run(_run())
        except RuntimeError:
            loop = asyncio.new_event_loop()
            try:
                loop.run_until_complete(_run())
            finally:
                loop.close()
        return published

    def closed_loop_step(self, payload: dict[str, Any] | None = None, secret: str | None = None) -> dict[str, Any]:
        data = payload or {}
        publish = bool(data.get("publish", True))
        simulator, gateway = self.ensure_started()
        with self._lock:
            simulator.step(1.0)
            hil = gateway.tick()
            telemetry = {
                point_id: point.value
                for point_id, point in hil.telemetry.items()
            }

            problem = build_scenario(
                scenario=str(data.get("scenario", "summer_heatwave")),  # type: ignore[arg-type]
                utility=str(data.get("utility", "pepco")),
                hours=int(data.get("hours", 4)),
                mode=str(data.get("mode", "grid")),  # type: ignore[arg-type]
            )
            mpc = RecedingHorizonMPC(horizon_steps=min(16, problem.n_steps), apply_steps=1)
            dispatch = mpc.solve_open_loop(problem)
            first = {
                "p_imp_kw": float(dispatch.trajectory.p_imp_kw[0]),
                "p_exp_kw": float(dispatch.trajectory.p_exp_kw[0]),
                "p_ch_kw": float(dispatch.trajectory.p_ch_kw[0]),
                "p_dis_kw": float(dispatch.trajectory.p_dis_kw[0]),
                "soc": float(dispatch.trajectory.soc[0]),
                "tz_c": float(dispatch.trajectory.tz_c[0]),
            }

            bess_w = (first["p_ch_kw"] - first["p_dis_kw"]) * 1000.0
            export_w = max(0.0, first["p_exp_kw"] * 1000.0)
            writes = []
            for point_id, value in (
                ("bess.power_w", bess_w),
                ("inverter.export_w", export_w),
            ):
                try:
                    result = gateway.write(point_id, value)
                    writes.append({
                        "point_id": result.point_id,
                        "requested": result.requested,
                        "applied": result.applied,
                        "clamped": result.clamped,
                    })
                except Exception as exc:
                    writes.append({"point_id": point_id, "error": str(exc)})

            feeder = self.feeder_solve()
            voltage_ok = (
                feeder["min_v_pu"] >= ANSI_V_MIN_PU - 1e-9
                and feeder["max_v_pu"] <= ANSI_V_MAX_PU + 1e-9
                and not feeder["ansi_violation_buses"]
            )
            thermal_ok = (not feeder["transformer"]["overload"]) and (
                feeder["transformer"]["hot_spot_c"] <= HOTSPOT_NORMAL_C + 15.0
            )

            published = []
            if publish:
                meter_kw = float(telemetry.get("meter.kw", first["p_imp_kw"] - first["p_exp_kw"]))
                frames = [
                    MicrogridMeterFrame(
                        neighborhood_block="bethesda-md",
                        meter_id="campus-pcc",
                        building_id="quantumestate-bethesda",
                        import_kw=max(0.0, meter_kw),
                        export_kw=max(0.0, -meter_kw),
                        voltage_v=max(1.0, float(telemetry.get("meter.voltage_v", 277.0))),
                        frequency_hz=max(1.0, float(telemetry.get("meter.frequency_hz", 60.0))),
                        power_factor=0.98,
                    ),
                    InverterStatusFrame(
                        building_id="quantumestate-bethesda",
                        neighborhood_block="bethesda-md",
                        inverter_id="inv-1",
                        dc_power_kw=max(0.0, float(telemetry.get("inverter.ac_power_w", 0.0)) / 1000.0),
                        ac_power_kw=max(0.0, float(telemetry.get("inverter.ac_power_w", 0.0)) / 1000.0),
                        efficiency=0.97,
                        temperature_c=34.0,
                        status="online",
                    ),
                    BuildingSensorFrame(
                        building_id="quantumestate-bethesda",
                        neighborhood_block="bethesda-md",
                        device_id="thermostat-1",
                        sensor_type="zone_temp",
                        value=float(telemetry.get("thermostat.zone_temp_f", 74.0)),
                        unit="degF",
                    ),
                ]
                published = self._publish_frames(frames)

            self.tick_count += 1
            unsigned = {
                "tick": self.tick_count,
                "timestamp": _utcnow().isoformat(),
                "hil_telemetry": telemetry,
                "mpc": {
                    "success": dispatch.success,
                    "solver": dispatch.solver,
                    "solve_time_s": dispatch.solve_time_s,
                    "peak_import_kw": dispatch.peak_import_kw,
                    "objective_usd": dispatch.objective_usd,
                    "first_step": first,
                },
                "dispatch_writes": writes,
                "feeder": {
                    "min_v_pu": feeder["min_v_pu"],
                    "max_v_pu": feeder["max_v_pu"],
                    "voltage_ok": voltage_ok,
                    "ansi_violation_buses": feeder["ansi_violation_buses"],
                    "transformer": feeder["transformer"],
                    "thermal_ok": thermal_ok,
                    "customer_nodes": feeder["customer_nodes"],
                },
                "gateway": {
                    "watchdog": hil.watchdog.state.value,
                    "protocols": {
                        "bacnet_ip": True,
                        "modbus_tcp": True,
                        "openadr_2_0b": gateway.openadr.heartbeat(),
                        "ieee_2030_5": gateway.ieee2030_5.heartbeat(),
                    },
                },
                "telemetry_published": published,
                "limits_ok": bool(voltage_ok and thermal_ok and dispatch.success),
            }
            canonical = json.dumps(_json_safe(unsigned), sort_keys=True, separators=(",", ":"))
            key = (secret or os.environ.get("SECRET_KEY") or "quantumestate-dev-secret-key-2024").encode()
            signature = hmac.new(key, canonical.encode(), hashlib.sha256).hexdigest()
            signed = dict(unsigned)
            signed["signature"] = signature
            signed["signed"] = True
            self.last_step = signed
            return _json_safe(signed)


_RUNTIME: PlatformRuntime | None = None
_RUNTIME_LOCK = threading.Lock()


def get_runtime() -> PlatformRuntime:
    global _RUNTIME
    with _RUNTIME_LOCK:
        if _RUNTIME is None:
            _RUNTIME = PlatformRuntime()
        return _RUNTIME


def reset_runtime() -> None:
    global _RUNTIME
    with _RUNTIME_LOCK:
        if _RUNTIME is not None:
            _RUNTIME.stop()
        _RUNTIME = None
