"""Deterministic command-line interface for the MPC optimizer."""

from __future__ import annotations

import argparse
import json
import sys

from mpc_optimizer.benchmark import format_report, run_benchmark
from mpc_optimizer.flask_adapter import dispatch_from_request
from mpc_optimizer.tariffs import list_utilities
from mpc_optimizer.types import ScenarioName, UtilityName


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mpc-optimizer",
        description="Maryland smart-building neighborhood microgrid MPC dispatch",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    solve = sub.add_parser("solve", help="solve one dispatch horizon")
    solve.add_argument("--scenario", choices=["summer_heatwave", "winter_polar_vortex"], default="summer_heatwave")
    solve.add_argument("--utility", choices=["pepco", "bge", "delmarva"], default="pepco")
    solve.add_argument("--hours", type=int, default=24, choices=[24, 48])
    solve.add_argument("--mode", choices=["grid", "island"], default="grid")
    solve.add_argument("--controller", choices=["mpc", "naive"], default="mpc")
    solve.add_argument("--receding-horizon", action="store_true")
    solve.add_argument("--json", action="store_true")

    bench = sub.add_parser("benchmark", help="compare MPC vs naive on Maryland design days")
    bench.add_argument("--scenario", choices=["summer_heatwave", "winter_polar_vortex", "all"], default="all")
    bench.add_argument("--utility", choices=["pepco", "bge", "delmarva", "all"], default="all")
    bench.add_argument("--hours", type=int, default=24, choices=[24, 48])
    bench.add_argument("--json", action="store_true")

    sub.add_parser("tariffs", help="print representative Maryland utility planning rates")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.command == "tariffs":
        print(json.dumps(list_utilities(), indent=2))
        return 0
    if args.command == "solve":
        payload = dispatch_from_request(
            {
                "scenario": args.scenario,
                "utility": args.utility,
                "hours": args.hours,
                "mode": args.mode,
                "controller": args.controller,
                "receding_horizon": args.receding_horizon,
            }
        )
        if args.json:
            # Trajectories are large; keep the CLI JSON focused unless requested in full.
            slim = {
                "success": payload["success"],
                "status": payload["status"],
                "objective_usd": payload["objective_usd"],
                "solve_time_s": payload["solve_time_s"],
                "peak_import_kw": payload["peak_import_kw"],
                "costs": payload["costs"],
                "unserved_kwh": payload["unserved_kwh"],
                "request": payload["request"],
                "island_survival_h": payload.get("island_survival_h"),
            }
            print(json.dumps(slim, indent=2))
        else:
            print(f"status: {payload['status']}")
            print(f"success: {payload['success']}")
            print(f"solve_time_s: {payload['solve_time_s']:.4f}")
            print(f"peak_import_kw: {payload['peak_import_kw']:.2f}")
            print(f"operating_cost_usd: {payload['costs']['total_usd']:.2f}")
            print(f"unserved_kwh: {payload['unserved_kwh']}")
        return 0 if payload["success"] else 2
    if args.command == "benchmark":
        scenarios: tuple[ScenarioName, ...]
        utilities: tuple[UtilityName, ...]
        scenarios = (
            ("summer_heatwave", "winter_polar_vortex")
            if args.scenario == "all"
            else (args.scenario,)
        )
        utilities = ("pepco", "bge", "delmarva") if args.utility == "all" else (args.utility,)
        reports = run_benchmark(scenarios, utilities, hours=args.hours)
        if args.json:
            print(json.dumps([r.as_dict() for r in reports], indent=2))
        else:
            print(format_report(reports))
        return 0
    parser.error(f"unknown command {args.command}")
    return 2


if __name__ == "__main__":
    sys.exit(main())
