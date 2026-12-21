# Maryland Solar/Load Probabilistic Forecaster & PJM Bidding Engine

Standalone package for Smart Building + Maryland neighborhood microgrids.
It lives entirely under `packages/market_forecast/` and does not modify the
root application, `frontend/`, or `backend/`.

## What it models

- **Clear-sky solar** at Bethesda / Silver Spring (39.0°N, 77.1°W) using
  Spencer declination, equation of time, Haurwitz and Ineichen-Perez GHI,
  Kasten-Czeplak cloud transmission, and NOCT cell-temperature derating.
- **Load**: commercial smart-building occupancy plus a 40-home neighborhood
  with cooling/heating degree-days, day-of-week schedules, and EV charging.
- **Probabilistic forecasts** on a 15-minute grid, 24–48 h horizon, with
  calibrated **P10 / P50 / P90** bands and MAE / RMSE / CRPS versus 24-hour
  persistence.
- **PJM PEPCO / BGE** day-ahead vs real-time LMP arbitrage, **RegD** fast
  frequency-regulation mileage revenue, and **5CP** capacity-tag avoidance.
- **Battery constraints**: SoC window, C-rate, cycle degradation, and a
  neighborhood islanding reserve floor.

Market prices are representative planning values for dispatch studies, not
live PJM settlements or customer bills.

## Install

```bash
cd packages/market_forecast
python -m pip install -e ".[dev]"
```

Runtime dependency: NumPy.

Without installing, run from the `packages/` directory so `market_forecast`
is importable:

```bash
cd packages
python -m market_forecast benchmark --zone PEPCO
```

## CLI

```bash
python -m market_forecast forecast --hours 48
python -m market_forecast score --hours 48
python -m market_forecast benchmark --zone PEPCO
python -m market_forecast benchmark --zone BGE --json
```

The benchmark compares risk-aware PJM bids against a tariff-only
self-consumption baseline and prints revenue, 5CP cost, and net-cost reduction.

## Tests

```bash
cd packages/market_forecast
python -m pytest
```

The suite checks physical bounds (zero night solar, non-negative load,
P10 ≤ P50 ≤ P90), accuracy versus persistence, PJM bid feasibility, battery
reserve invariants, and CLI output.
