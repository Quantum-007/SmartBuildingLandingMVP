# Maryland Microgrid MPC Optimizer

Standalone receding-horizon Model Predictive Control package for smart-building
and neighborhood microgrid dispatch in Maryland. The engine solves a linear
program over a 24–48 hour horizon at 15-minute resolution with HiGHS
(`scipy.optimize.linprog`).

This package is intentionally isolated under `packages/mpc_optimizer/` so a
Flask backend can adopt it without changing existing application modules.

## What it models

- **2R2C thermal mass** (zone air + envelope/mass) with exact zero-order-hold
  discretization, ASHRAE-style comfort bands, and HVAC pre-cooling / pre-heating.
- **Battery energy storage**: SoC dynamics, charge/discharge efficiency, C-rate
  and inverter limits, throughput degradation cost, and a reserve SoC floor for
  islanding.
- **Rooftop PV, CHP, base load, EV fleet charging, and flexible heat-pump DHW**.
- **Maryland tariffs** for Pepco MD, BGE, and Delmarva: seasonal TOU energy
  rates, monthly peak demand charges ($/kW), PJM 5CP event adders, and COMAR
  net-metering / community-microgrid export credits.
- **N-1 island mode** with tiered load shedding: clinic / community center
  (tier 1), residential essentials (tier 2), discretionary load (tier 3).

Tariff numbers are representative planning rates for dispatch studies, not
customer bills.

## Install

```bash
cd packages/mpc_optimizer
python -m pip install -e ".[dev]"
```

Runtime dependencies are NumPy and SciPy only.

## CLI

```bash
python -m mpc_optimizer solve --scenario summer_heatwave --utility pepco --hours 24
python -m mpc_optimizer solve --scenario winter_polar_vortex --utility bge --mode island
python -m mpc_optimizer benchmark --utility pepco
python -m mpc_optimizer tariffs
python scripts/benchmark.py --json
```

The benchmark reports cost savings %, peak-kW reduction %, and island survival
hours for MPC versus a naive rule-based dispatcher.

## Flask adapter

```python
from mpc_optimizer.flask_adapter import dispatch_from_request, register_flask_routes

# Framework-free:
result = dispatch_from_request({"scenario": "summer_heatwave", "utility": "pepco"})

# Optional Flask wiring:
register_flask_routes(app, url_prefix="/api/v1/mpc")
```

## Tests

```bash
cd packages/mpc_optimizer
python -m pytest
```

The suite covers feasibility, energy conservation, comfort bounds, battery
invariants, peak shaving, island priority, and a 24-hour solve-time budget of
200 ms.
