# Smart Building + Maryland Neighborhood Power Platform

QuantumEstate is a judge-ready full-stack platform that combines a React operations dashboard with a Flask API and four engineering packages: a 12.47 kV feeder digital twin, a HiGHS receding-horizon MPC optimizer, a protocol gateway with HIL simulation, and a telemetry fan-out bus.

## Architecture

```
frontend/                 React + Vite + Tailwind dashboard
  /  /product  /docs  /demo  /owner  /super  /energy  /neighborhood
backend/                  Flask API
  /api/v1/neighborhood    Maryland microgrid, Pepco/BGE/Delmarva/Potomac Edison/SMECO tariffs
  /api/v1/mpc             HiGHS LP/MPC dispatch + utility benchmark
  /api/v1/feeder          DistFlow solve, islanding, SAIDI/SAIFI resilience
  /api/v1/gateway         BACnet/IP, Modbus TCP, OpenADR 2.0b, IEEE 2030.5 HIL
  /api/v1/platform/step   Closed-loop tick: HIL -> MPC -> feeder limits -> signed telemetry
  /api/v1/platform/roi    Maryland ROI and microgrid sizing planner
packages/feeder_twin      12.47 kV Pepco-class DistFlow / LinDistFlow twin
packages/mpc_optimizer    15-min receding-horizon HiGHS MPC + 2R2C thermal model
packages/protocol_gateway Protocol adapters, safety clamps, watchdog failover
packages/telemetry_stream FastAPI WebSocket/SSE bus
infra/                    TimescaleDB migrations and Docker Compose
```

```
[React Control Room] --REST--> [Flask platform blueprint]
                                   |-- mpc_optimizer (HiGHS)
                                   |-- feeder_twin (DistFlow, ANSI C84.1, IEEE C57.91)
                                   |-- protocol_gateway (HIL + OpenADR)
                                   '-- telemetry_stream (optional publish)
```

## Benchmarks

Measured locally on the Maryland summer heatwave design day (Pepco, 24 h):

| Study | Result |
| --- | --- |
| MPC vs naive cost savings | 89.05% ($86.05 vs $786.06) |
| Peak shaving | 15.25% (180.0 kW vs 212.4 kW) |
| MPC island survival vs naive | 24.0 h vs 2.25 h |
| HiGHS solve time | 22.9 ms |
| Feeder | 40 neighborhood nodes, DistFlow 0.973–1.000 pu |
| Voltage band | ANSI C84.1 Range A, 0.95–1.05 pu |
| Resilience (Monte Carlo) | SAIDI −62.2%, SAIFI −46.6% vs baseline |

Exact numbers are produced by `GET /api/v1/mpc/benchmark` and `GET /api/v1/feeder/resilience`.

## Prerequisites

- Node.js 20+
- npm 10+
- Python 3.11+

## One-command setup, test, and run

```bash
make install
make test
make build
make up
```

`make test` runs every Python suite (`backend/`, all four `packages/*`, and `tests/test_closed_loop_integration.py`) plus frontend Vitest. `make up` starts the Flask API on [http://localhost:5000](http://localhost:5000) and the dashboard on [http://localhost:3000](http://localhost:3000).

Individual targets:

```bash
make test-python
make test-frontend
```

Default local admin account:

- Email: `admin@quantumestate.com`
- Password: `admin123`

Neighborhood routes require a JWT from `POST /api/v1/auth/login`. Engineering routes under `/api/v1/mpc`, `/api/v1/feeder`, `/api/v1/gateway`, and `/api/v1/platform` are open for the control-room demo.

## Manual run

Backend:

```bash
python3 -m pip install -r backend/requirements.txt
python3 -m pip install -e packages/feeder_twin -e packages/mpc_optimizer -e packages/telemetry_stream -e packages/protocol_gateway
python3 backend/src/main.py
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

The Vite dev server proxies `/api` to `http://localhost:5000`. If the API is down, the Grid Engineering Control Room uses deterministic fallback data.

## Tests

```bash
make test-python
cd frontend && npm test && npm run build
```

## API overview

| Area | Prefix |
| --- | --- |
| Auth | `/api/v1/auth` |
| Neighborhood microgrid | `/api/v1/neighborhood` |
| MPC optimize / benchmark | `/api/v1/mpc/optimize`, `/api/v1/mpc/benchmark` |
| Feeder twin | `/api/v1/feeder/solve`, `/api/v1/feeder/island`, `/api/v1/feeder/resilience` |
| Protocol gateway | `/api/v1/gateway/status`, `/api/v1/gateway/dispatch`, `/api/v1/gateway/openadr-event` |
| Closed-loop tick | `/api/v1/platform/step` |
| Maryland ROI planner | `/api/v1/platform/roi` |
