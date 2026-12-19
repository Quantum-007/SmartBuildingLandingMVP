"""High-level digital-twin orchestrator."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from feeder_twin.islanding import black_start_sequence, evaluate_island
from feeder_twin.loads import day_ahead_snapshots, snapshot_loads
from feeder_twin.montecarlo import run_monte_carlo
from feeder_twin.network import FeederNetwork, build_maryland_feeder
from feeder_twin.powerflow import kirchhoff_residuals, solve_power_flow
from feeder_twin.thermal import TransformerThermalModel
from feeder_twin.types import (
    IslandingReport,
    MonteCarloReport,
    PowerFlowResult,
    Season,
    SolverKind,
    ThermalState,
)
from feeder_twin.weather import generate_weather


@dataclass
class HourResult:
    hour: int
    power_flow: PowerFlowResult
    thermal: ThermalState
    building_export_kw: float
    kcl_kw: float


@dataclass
class DayStudy:
    season: str
    hours: list[HourResult]
    islanding: IslandingReport
    black_start: list[str]
    min_v_pu: float
    max_v_pu: float
    ansi_violation_hours: int
    reverse_flow_hours: int
    peak_hot_spot_c: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "season": self.season,
            "min_v_pu": self.min_v_pu,
            "max_v_pu": self.max_v_pu,
            "ansi_violation_hours": self.ansi_violation_hours,
            "reverse_flow_hours": self.reverse_flow_hours,
            "peak_hot_spot_c": self.peak_hot_spot_c,
            "black_start": self.black_start,
            "islanding": {
                "feasible": self.islanding.feasible,
                "black_start_ok": self.islanding.black_start_ok,
                "reserve_kw": self.islanding.reserve_kw,
                "frequency_hz": self.islanding.frequency_hz,
                "min_v_pu": self.islanding.min_v_pu,
                "notes": self.islanding.notes,
            },
            "hours": [
                {
                    "hour": h.hour,
                    "min_v_pu": h.power_flow.min_v_pu,
                    "max_v_pu": h.power_flow.max_v_pu,
                    "loss_kw": h.power_flow.total_loss_kw,
                    "slack_p_kw": h.power_flow.slack_p_kw,
                    "reverse_power_flow": h.power_flow.reverse_power_flow,
                    "ansi_violations": h.power_flow.ansi_violation_buses,
                    "hot_spot_c": h.thermal.hot_spot_c,
                    "top_oil_c": h.thermal.top_oil_c,
                    "building_export_kw": h.building_export_kw,
                    "kcl_kw": h.kcl_kw,
                }
                for h in self.hours
            ],
        }


class FeederTwin:
    """Maryland neighborhood feeder digital twin."""

    def __init__(self, network: FeederNetwork | None = None) -> None:
        self.network = network or build_maryland_feeder()

    def solve(
        self,
        solver: SolverKind | str = SolverKind.DISTFLOW,
        v_slack: float = 1.0,
    ) -> PowerFlowResult:
        return solve_power_flow(self.network, solver=solver, v_slack=v_slack)

    def run_day(
        self,
        season: Season | str = Season.SUMMER_HEATWAVE,
        hours: int = 24,
        seed: int = 7,
        solver: SolverKind | str = SolverKind.DISTFLOW,
    ) -> DayStudy:
        weather = generate_weather(season, hours=hours, seed=seed)
        snaps = day_ahead_snapshots(self.network, weather, islanded=False)
        building = next(b for b in self.network.buses if b.name.startswith("Quantum Estate"))
        thermal = TransformerThermalModel(rating_kva=building.transformer_kva)
        thermal.reset(weather[0].temp_c, 0.35)
        hour_rows: list[HourResult] = []
        ansi_hours = 0
        reverse_hours = 0
        peak_hot = 0.0
        min_v = 2.0
        max_v = 0.0
        for pt, snap in zip(weather, snaps, strict=True):
            loaded = self.network.with_injections(snap.p_kw, snap.q_kvar)
            pf = solve_power_flow(loaded, solver=solver)
            kcl = kirchhoff_residuals(loaded, pf)["max_kcl_kw"]
            kva = (snap.p_kw[building.idx] ** 2 + snap.q_kvar[building.idx] ** 2) ** 0.5
            state = thermal.step(1.0, abs(kva), pt.temp_c)
            peak_hot = max(peak_hot, state.hot_spot_c)
            min_v = min(min_v, pf.min_v_pu)
            max_v = max(max_v, pf.max_v_pu)
            if pf.ansi_violation_buses:
                ansi_hours += 1
            building_branch = next(br for br in pf.branches if br.to_bus == building.idx)
            if pf.reverse_power_flow or building_branch.reverse_flow or snap.building_export_kw > 0.0:
                reverse_hours += 1
            hour_rows.append(
                HourResult(
                    hour=pt.hour,
                    power_flow=pf,
                    thermal=state,
                    building_export_kw=snap.building_export_kw,
                    kcl_kw=kcl,
                )
            )

        island_weather = weather[min(11, len(weather) - 1)]
        island_snap = snapshot_loads(self.network, island_weather, building_battery_kw=0.0)
        island_net = self.network.with_injections(island_snap.p_kw, island_snap.q_kvar)
        island = evaluate_island(
            island_net,
            island_snap,
            available_kw=building.battery_kw,
        )
        return DayStudy(
            season=Season(season).value,
            hours=hour_rows,
            islanding=island,
            black_start=black_start_sequence(self.network),
            min_v_pu=min_v,
            max_v_pu=max_v,
            ansi_violation_hours=ansi_hours,
            reverse_flow_hours=reverse_hours,
            peak_hot_spot_c=peak_hot,
        )

    def resilience(
        self,
        trials: int = 24,
        hours: int = 24,
        seed: int = 42,
        season: Season | str = Season.SUMMER_HEATWAVE,
    ) -> MonteCarloReport:
        return run_monte_carlo(
            trials=trials,
            hours=hours,
            seed=seed,
            season=season,
            network=self.network,
        )
