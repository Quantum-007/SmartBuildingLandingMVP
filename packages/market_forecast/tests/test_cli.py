"""CLI contract: python -m market_forecast benchmark --zone PEPCO."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from market_forecast.cli import main

PACKAGES_DIR = Path(__file__).resolve().parents[2]


def test_cli_forecast_text(capsys):
    rc = main(["forecast", "--hours", "24"])
    captured = capsys.readouterr()
    assert rc == 0
    assert "forecast 24h" in captured.out
    assert "solar P50 peak kW" in captured.out
    assert "load  P50 peak kW" in captured.out


def test_cli_score_reports_persistence(capsys):
    rc = main(["score", "--hours", "24"])
    captured = capsys.readouterr()
    assert rc == 0
    assert "MAE" in captured.out
    assert "CRPS" in captured.out
    assert "beats persistence: True" in captured.out


def test_cli_benchmark_pepco_table(capsys):
    rc = main(["benchmark", "--zone", "PEPCO"])
    captured = capsys.readouterr()
    assert rc == 0
    assert "zone=PEPCO" in captured.out
    assert "tariff-only" in captured.out
    assert "pjm-market" in captured.out
    assert "RegD mileage revenue USD" in captured.out
    assert "5CP capacity cost USD" in captured.out
    assert "cost reduction:" in captured.out
    assert "market plan feasible: True" in captured.out


def test_cli_benchmark_json_bge(capsys):
    rc = main(["benchmark", "--zone", "BGE", "--json"])
    captured = capsys.readouterr()
    assert rc == 0
    payload = json.loads(captured.out)
    assert payload["zone"] == "BGE"
    assert payload["market"]["feasible"] is True
    assert payload["cost_reduction_usd"] > 0.0
    assert "regd_revenue_usd" in payload["market"]


def test_module_entrypoint_benchmark_pepco():
    env = os.environ.copy()
    env["PYTHONPATH"] = str(PACKAGES_DIR) + os.pathsep + env.get("PYTHONPATH", "")
    proc = subprocess.run(
        [sys.executable, "-m", "market_forecast", "benchmark", "--zone", "PEPCO"],
        check=False,
        capture_output=True,
        text=True,
        env=env,
        cwd=str(PACKAGES_DIR),
    )
    assert proc.returncode == 0, proc.stderr
    assert "zone=PEPCO" in proc.stdout
    assert "cost reduction:" in proc.stdout
    assert "pjm-market" in proc.stdout
