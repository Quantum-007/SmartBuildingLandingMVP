"""Deterministic CLI for forecasts and PJM wholesale benchmarks."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime

from market_forecast.forecaster import (
    MARYLAND_TZ,
    evaluate_forecast,
    format_accuracy_table,
)
from market_forecast.pjm_bidding import default_forecast, format_benchmark_table, run_benchmark


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="market_forecast",
        description="Maryland solar/load probabilistic forecaster and PJM bidding engine",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    fcst = sub.add_parser("forecast", help="issue a 15-minute P10/P50/P90 forecast")
    fcst.add_argument("--hours", type=int, default=48, choices=[24, 48])
    fcst.add_argument("--json", action="store_true")

    score = sub.add_parser("score", help="score the forecaster against 24-hour persistence")
    score.add_argument("--hours", type=int, default=48, choices=[24, 48])
    score.add_argument("--json", action="store_true")

    bench = sub.add_parser("benchmark", help="compare PJM market bids with a tariff-only baseline")
    bench.add_argument("--zone", default="PEPCO", help="PJM zone: PEPCO or BGE")
    bench.add_argument("--hours", type=int, default=48, choices=[24, 48])
    bench.add_argument("--json", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.command == "forecast":
        result = default_forecast(horizon_hours=args.hours)
        if args.json:
            payload = {
                "horizon_hours": result.horizon_hours,
                "n_steps": result.n_steps,
                "step_minutes": result.step_minutes,
                "start": result.timestamps[0].isoformat(),
                "solar_p50_peak_kw": float(result.solar_kw.p50.max()),
                "load_p50_peak_kw": float(result.load_kw.p50.max()),
                "calibration": result.calibration,
            }
            print(json.dumps(payload, indent=2))
        else:
            print(
                f"forecast {result.horizon_hours}h  steps={result.n_steps}  "
                f"start={result.timestamps[0].isoformat()}"
            )
            print(f"solar P50 peak kW: {result.solar_kw.p50.max():.2f}")
            print(f"load  P50 peak kW: {result.load_kw.p50.max():.2f}")
            print(f"night solar max kW: {result.solar_kw.p50[result.ghi_wm2 <= 1.0].max() if (result.ghi_wm2 <= 1.0).any() else 0.0:.4f}")
        return 0
    if args.command == "score":
        start = datetime(2026, 7, 13, 0, 0, tzinfo=MARYLAND_TZ)
        _, report, _ = evaluate_forecast(start, horizon_hours=args.hours)
        if args.json:
            print(json.dumps(report.as_dict(), indent=2))
        else:
            print(format_accuracy_table(report))
            print(f"beats persistence: {report.beats_persistence()}")
        return 0
    if args.command == "benchmark":
        report = run_benchmark(zone=args.zone, horizon_hours=args.hours)
        if args.json:
            print(json.dumps(report.as_dict(), indent=2))
        else:
            print(format_benchmark_table(report))
        return 0 if report.market.feasible and report.baseline.feasible else 2
    parser.error(f"unknown command {args.command}")
    return 2


if __name__ == "__main__":
    sys.exit(main())
