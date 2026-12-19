"""Deterministic MPC vs naive benchmark on Maryland design days."""

from __future__ import annotations

import argparse
import json
from typing import Iterable

from mpc_optimizer.metrics import ComparisonReport, compare_controllers
from mpc_optimizer.mpc import solve_dispatch
from mpc_optimizer.naive import simulate_naive
from mpc_optimizer.scenarios import build_scenario, island_problem
from mpc_optimizer.types import ScenarioName, UtilityName

DEFAULT_SCENARIOS: tuple[ScenarioName, ...] = ("summer_heatwave", "winter_polar_vortex")
DEFAULT_UTILITIES: tuple[UtilityName, ...] = ("pepco", "bge", "delmarva")


def run_case(
    scenario: ScenarioName,
    utility: UtilityName,
    *,
    hours: int = 24,
) -> ComparisonReport:
    grid = build_scenario(scenario=scenario, utility=utility, hours=hours, mode="grid")
    island = island_problem(grid, stressed=True)
    mpc = solve_dispatch(grid)
    naive = simulate_naive(grid)
    if not mpc.success:
        raise RuntimeError(f"MPC failed for {grid.name}: {mpc.message}")
    mpc_island = solve_dispatch(island)
    naive_island = simulate_naive(island)
    if not mpc_island.success:
        raise RuntimeError(f"Island MPC failed for {island.name}: {mpc_island.message}")
    return compare_controllers(grid, mpc, naive, mpc_island=mpc_island, naive_island=naive_island)


def run_benchmark(
    scenarios: Iterable[ScenarioName] = DEFAULT_SCENARIOS,
    utilities: Iterable[UtilityName] = DEFAULT_UTILITIES,
    *,
    hours: int = 24,
) -> list[ComparisonReport]:
    reports = []
    for scenario in scenarios:
        for utility in utilities:
            reports.append(run_case(scenario, utility, hours=hours))
    return reports


def format_report(reports: list[ComparisonReport]) -> str:
    lines = [
        "Maryland neighborhood microgrid dispatch benchmark",
        "MPC (HiGHS LP) vs naive rule-based controller",
        "",
        f"{'scenario':<42} {'save%':>7} {'peak%':>7} {'mpc$':>9} {'naive$':>9} {'mpc_pk':>8} {'nv_pk':>8} {'isl_mpc':>8} {'isl_nv':>8} {'ms':>7}",
    ]
    for row in reports:
        lines.append(
            f"{row.scenario:<42} {row.cost_savings_pct:7.2f} {row.peak_reduction_pct:7.2f} "
            f"{row.mpc_cost_usd:9.2f} {row.naive_cost_usd:9.2f} {row.mpc_peak_kw:8.1f} {row.naive_peak_kw:8.1f} "
            f"{row.mpc_island_survival_h:8.2f} {row.naive_island_survival_h:8.2f} {1000.0 * row.mpc_solve_time_s:7.1f}"
        )
    if reports:
        avg_save = sum(r.cost_savings_pct for r in reports) / len(reports)
        avg_peak = sum(r.peak_reduction_pct for r in reports) / len(reports)
        lines.extend(
            [
                "",
                f"Average cost savings: {avg_save:.2f}%",
                f"Average peak reduction: {avg_peak:.2f}%",
            ]
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compare MPC vs naive Maryland microgrid dispatch")
    parser.add_argument("--scenario", choices=["summer_heatwave", "winter_polar_vortex", "all"], default="all")
    parser.add_argument("--utility", choices=["pepco", "bge", "delmarva", "all"], default="all")
    parser.add_argument("--hours", type=int, default=24, choices=[24, 48])
    parser.add_argument("--json", action="store_true", help="emit JSON instead of a text table")
    args = parser.parse_args(argv)
    scenarios = DEFAULT_SCENARIOS if args.scenario == "all" else (args.scenario,)
    utilities = DEFAULT_UTILITIES if args.utility == "all" else (args.utility,)
    reports = run_benchmark(scenarios, utilities, hours=args.hours)
    if args.json:
        print(json.dumps([r.as_dict() for r in reports], indent=2))
    else:
        print(format_report(reports))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
