"""Command-line demo for the Maryland feeder digital twin."""

from __future__ import annotations

import argparse
import json
import sys

from feeder_twin.simulator import FeederTwin
from feeder_twin.types import Season, SolverKind


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="feeder-twin",
        description="Maryland neighborhood distribution feeder digital twin",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    demo = sub.add_parser("demo", help="Run a 24-hour physics demo")
    demo.add_argument("--season", choices=[s.value for s in Season], default=Season.SUMMER_HEATWAVE.value)
    demo.add_argument("--hours", type=int, default=24)
    demo.add_argument("--seed", type=int, default=7)
    demo.add_argument("--solver", choices=[s.value for s in SolverKind], default=SolverKind.DISTFLOW.value)
    demo.add_argument("--json", action="store_true")

    mc = sub.add_parser("montecarlo", help="Run Monte Carlo resilience stress tests")
    mc.add_argument("--trials", type=int, default=24)
    mc.add_argument("--hours", type=int, default=24)
    mc.add_argument("--seed", type=int, default=42)
    mc.add_argument("--season", choices=[s.value for s in Season], default=Season.SUMMER_HEATWAVE.value)
    mc.add_argument("--json", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    twin = FeederTwin()
    if args.command == "demo":
        study = twin.run_day(season=args.season, hours=args.hours, seed=args.seed, solver=args.solver)
        payload = study.to_dict()
        if args.json:
            json.dump(payload, sys.stdout, indent=2)
            sys.stdout.write("\n")
        else:
            print(f"Feeder: {twin.network.name}")
            print(f"Customer nodes: {twin.network.n_customers()}")
            print(f"Season: {study.season}  hours: {args.hours}  solver: {args.solver}")
            print(f"Voltage range: {study.min_v_pu:.4f} .. {study.max_v_pu:.4f} p.u.")
            print(f"ANSI violation hours: {study.ansi_violation_hours}")
            print(f"Reverse-flow hours: {study.reverse_flow_hours}")
            print(f"Peak building hot-spot: {study.peak_hot_spot_c:.2f} °C")
            print(
                "Islanding: "
                f"feasible={study.islanding.feasible} "
                f"black_start={study.islanding.black_start_ok} "
                f"f={study.islanding.frequency_hz:.3f} Hz "
                f"Vmin={study.islanding.min_v_pu:.4f}"
            )
            print("Black-start order: " + " -> ".join(study.black_start))
        return 0

    report = twin.resilience(trials=args.trials, hours=args.hours, seed=args.seed, season=args.season)
    payload = report.to_dict()
    if args.json:
        json.dump(payload, sys.stdout, indent=2)
        sys.stdout.write("\n")
    else:
        print(f"Monte Carlo seed={report.seed} trials={report.trials} season={report.season}")
        print(
            f"Baseline SAIDI={report.baseline.saidi_minutes:.2f} min  "
            f"SAIFI={report.baseline.saifi:.3f}  "
            f"unserved={report.baseline.unserved_energy_kwh:.1f} kWh"
        )
        print(
            f"Twin     SAIDI={report.twin.saidi_minutes:.2f} min  "
            f"SAIFI={report.twin.saifi:.3f}  "
            f"unserved={report.twin.unserved_energy_kwh:.1f} kWh"
        )
        print(
            f"Improvement SAIDI={report.saidi_improvement_pct:.1f}%  "
            f"SAIFI={report.saifi_improvement_pct:.1f}%"
        )
        print(
            f"Twin voltage violation rate={report.twin.voltage_violation_rate:.4f}  "
            f"critical uptime={report.twin.critical_node_uptime_pct:.2f}%"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
