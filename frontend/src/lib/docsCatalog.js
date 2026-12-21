export const DOC_SECTIONS = [
  { id: 'overview', label: 'Overview' },
  { id: 'mpc_optimizer', label: 'mpc_optimizer' },
  { id: 'feeder_twin', label: 'feeder_twin' },
  { id: 'protocol_gateway', label: 'protocol_gateway' },
  { id: 'telemetry_stream', label: 'telemetry_stream' },
  { id: 'flask', label: 'Flask backend' },
  { id: 'compose', label: 'Docker Compose' },
  { id: 'api', label: 'API explorer' },
]

export const DOC_ARTICLES = [
  {
    id: 'platform-overview',
    section: 'overview',
    title: 'Quantum Smart Building platform overview',
    tags: ['architecture', 'maryland', 'flask', 'react'],
    summary: 'Judge-ready stack that joins the React dashboard, Flask API, and four engineering packages.',
    body: [
      'QuantumEstate is a Maryland campus microgrid platform. The React app talks to Flask over /api/v1. Flask wires mpc_optimizer, feeder_twin, protocol_gateway, and optional telemetry_stream publish on each closed-loop tick.',
      'Neighborhood routes under /api/v1/neighborhood require a JWT from POST /api/v1/auth/login. Engineering routes under /api/v1/mpc, /api/v1/feeder, /api/v1/gateway, /api/v1/platform, and /api/v1/platform/roi stay open for the control-room and product demos.',
      'Verified design-day results on the Pepco summer heatwave study: 89.05% MPC cost savings, 24 h vs 2.25 h island survival, 22.9 ms HiGHS solves, 0.973–1.000 pu across 40 nodes, and SAIDI −62.2%.',
    ],
  },
  {
    id: 'mpc-optimizer',
    section: 'mpc_optimizer',
    title: 'mpc_optimizer — HiGHS receding-horizon dispatch',
    tags: ['mpc', 'highs', 'tariff', 'battery', 'island'],
    summary: '15-minute MPC with 2R2C thermal mass, BESS, PV, and Maryland TOU / demand charges.',
    body: [
      'packages/mpc_optimizer solves a linear program over a 24–48 hour horizon with scipy.optimize.linprog and HiGHS. The model includes zone air and envelope thermal states, battery SoC, C-rate limits, rooftop PV, and island load-shedding tiers.',
      'CLI: python -m mpc_optimizer benchmark --utility pepco. Flask: GET /api/v1/mpc/benchmark?utility=pepco&scenario=summer_heatwave&hours=24 and POST /api/v1/mpc/optimize.',
      'The package tariff library currently covers Pepco MD, BGE, and Delmarva. The Flask neighborhood and ROI services also model Potomac Edison and SMECO.',
    ],
  },
  {
    id: 'feeder-twin',
    section: 'feeder_twin',
    title: 'feeder_twin — 12.47 kV DistFlow neighborhood twin',
    tags: ['distflow', 'ansi', 'saidi', 'islanding', 'voltage'],
    summary: 'Pepco-class radial feeder serving the campus and 40 neighborhood nodes.',
    body: [
      'packages/feeder_twin runs DistFlow / LinDistFlow power flow, ANSI C84.1 Range A checks (0.95–1.05 pu), IEEE C57.91 transformer thermal dynamics, Maryland weather/load profiles, islanding, and Monte Carlo SAIDI/SAIFI scoring.',
      'CLI: python3 -m feeder_twin demo --season summer_heatwave --hours 24. Flask: GET /api/v1/feeder/solve, POST /api/v1/feeder/island, GET /api/v1/feeder/resilience.',
      'The verified DistFlow snapshot holds 0.973–1.000 pu across 40 customer nodes. Monte Carlo resilience reports SAIDI −62.2% and SAIFI −46.6% versus baseline.',
    ],
  },
  {
    id: 'protocol-gateway',
    section: 'protocol_gateway',
    title: 'protocol_gateway — BACnet, Modbus, OpenADR, IEEE 2030.5',
    tags: ['bacnet', 'modbus', 'openadr', 'ieee2030.5', 'hil', 'watchdog'],
    summary: 'Field protocol adapters, safety clamps, HIL simulator, and edge watchdog failover.',
    body: [
      'packages/protocol_gateway speaks BACnet/IP for building automation, Modbus TCP for inverters and meters, OpenADR 2.0b for Pepco/BGE/PJM demand response, and IEEE 2030.5 for DER export limits and volt-VAR curves.',
      'Setpoint writes are clamped before they leave the gateway. The watchdog quarantines stale telemetry and fails over to conservative fallbacks. The HIL simulator binds the four protocols on localhost ephemeral ports.',
      'Flask: GET /api/v1/gateway/status, POST /api/v1/gateway/dispatch, POST /api/v1/gateway/openadr-event.',
    ],
  },
  {
    id: 'telemetry-stream',
    section: 'telemetry_stream',
    title: 'telemetry_stream — ingest, SSE, and WebSocket fan-out',
    tags: ['telemetry', 'sse', 'websocket', 'prometheus', 'timescale'],
    summary: 'Async bus for building sensors, neighborhood meters, and inverter frames.',
    body: [
      'packages/telemetry_stream exposes POST /v1/ingest, GET /v1/stream/sse, WS /v1/stream/ws, GET /v1/replay, GET /metrics, GET /healthz, and GET /readyz. Topic filters include building_id, neighborhood_block, severity, and frame_type.',
      'The streamer runs without TimescaleDB or Redis when TELEMETRY_DATABASE_URL and TELEMETRY_REDIS_URL are unset. Docker Compose in infra/ sets both so ingest is persisted.',
      'The Flask closed-loop tick can publish signed frames onto this bus when publish is true.',
    ],
  },
  {
    id: 'flask-backend',
    section: 'flask',
    title: 'Flask backend and platform blueprint',
    tags: ['flask', 'jwt', 'neighborhood', 'platform', 'roi'],
    summary: 'Application factory, JWT neighborhood API, and open engineering routes.',
    body: [
      'backend/src/main.py creates the Flask app, registers blueprints, seeds the Bethesda neighborhood, and serves the built React app from backend/src/static when present.',
      'Default local admin: admin@quantumestate.com / admin123. Health: GET /api/health. ROI planner: GET or POST /api/v1/platform/roi with utility, building_sqft, solar_kw, battery_kwh, and homes.',
      'Closed-loop tick: POST /api/v1/platform/step with { "publish": true, "hours": 4 }. The runtime starts the HIL gateway, runs MPC, checks feeder limits, and optionally signs telemetry.',
    ],
  },
  {
    id: 'docker-compose',
    section: 'compose',
    title: 'Docker Compose deployment',
    tags: ['docker', 'compose', 'timescaledb', 'redis', 'make'],
    summary: 'Telemetry stack in infra/ plus local make up for Flask and Vite.',
    body: [
      'From the repository root: docker compose -f infra/docker-compose.yml up --build. This starts TimescaleDB on 5432, Redis on 6379, and the telemetry API on http://localhost:8080.',
      'Health checks: curl -fsS http://localhost:8080/healthz and curl -fsS http://localhost:8080/readyz. Migrations 001–005 run on first TimescaleDB boot.',
      'For the judge dashboard, use make install && make up. Flask listens on http://localhost:5000 and Vite on http://localhost:3000 with /api proxied to the backend.',
    ],
  },
  {
    id: 'api-reference',
    section: 'api',
    title: 'Live API reference',
    tags: ['api', 'benchmark', 'feeder', 'gateway', 'step'],
    summary: 'Open engineering endpoints used by the Try-It explorer.',
    body: [
      'GET /api/v1/mpc/benchmark — MPC versus naive cost, peak, island survival, and HiGHS solve time.',
      'GET /api/v1/feeder/solve — DistFlow snapshot with per-node voltages and transformer thermal state.',
      'GET /api/v1/gateway/status — HIL protocol health, watchdog state, and latest telemetry points.',
      'POST /api/v1/platform/step — one closed-loop tick across gateway, MPC, feeder limits, and signed telemetry.',
    ],
  },
]

export function searchDocs(query, articles = DOC_ARTICLES) {
  const needle = String(query || '').trim().toLowerCase()
  if (!needle) return articles
  return articles.filter((article) => {
    const haystack = [article.title, article.summary, article.section, ...(article.tags || []), ...(article.body || [])]
      .join(' ')
      .toLowerCase()
    return haystack.includes(needle)
  })
}
