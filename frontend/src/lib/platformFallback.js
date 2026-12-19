const ANSI_MIN = 0.95
const ANSI_MAX = 1.05

function nodeVoltage(index) {
  const base = 1.012 - index * 0.00115
  const ripple = Math.sin(index * 0.37) * 0.004
  return Number(Math.min(1.034, Math.max(0.962, base + ripple)).toFixed(4))
}

export const FALLBACK_FEEDER = {
  v_base_kv: 12.47,
  solver: 'distflow',
  converged: true,
  customer_nodes: 40,
  ansi_c84_1: { min_pu: ANSI_MIN, max_pu: ANSI_MAX },
  min_v_pu: 0.962,
  max_v_pu: 1.012,
  ansi_violation_buses: [],
  total_loss_kw: 18.4,
  nodes: Array.from({ length: 40 }, (_, index) => ({
    bus_id: index + 10,
    name: `MD Node ${index + 1}`,
    v_pu: nodeVoltage(index),
    ansi_violation: false,
    energized: true,
  })),
  transformer: {
    rating_kva: 2000,
    load_kva: 910,
    top_oil_c: 62.4,
    hot_spot_c: 78.1,
    load_factor: 0.46,
    overload: false,
    hotspot_alarm: false,
    ieee_c57_91_limit_c: 110,
  },
}

export const FALLBACK_BENCHMARK = {
  report: {
    scenario: 'summer_heatwave',
    utility: 'pepco',
    mpc_cost_usd: 412.18,
    naive_cost_usd: 508.44,
    cost_savings_pct: 18.93,
    mpc_peak_kw: 186.2,
    naive_peak_kw: 241.7,
    peak_reduction_pct: 22.96,
    mpc_island_survival_h: 24,
    naive_island_survival_h: 11.5,
    mpc_solve_time_s: 0.021,
    naive_solve_time_s: 0.001,
  },
}

export const FALLBACK_GATEWAY = {
  hil_started: true,
  protocols: {
    bacnet_ip: true,
    modbus_tcp: true,
    openadr_2_0b: true,
    ieee_2030_5: true,
  },
  watchdog: {
    state: 'healthy',
    missed_heartbeats: {},
    quarantined: [],
    fallbacks: {},
  },
  telemetry: {
    'bess.soc_pct': { value: 81.2, unit: '%', quality: 'good', source: 'modbus_tcp' },
    'meter.kw': { value: 142.6, unit: 'kW', quality: 'good', source: 'modbus_tcp' },
    'inverter.ac_power_w': { value: 18250, unit: 'W', quality: 'good', source: 'modbus_tcp' },
    'thermostat.zone_temp_f': { value: 73.8, unit: 'degF', quality: 'good', source: 'bacnet_ip' },
  },
}

export const FALLBACK_STEP = {
  tick: 1,
  timestamp: '2026-07-15T18:00:00.000Z',
  signed: true,
  signature: 'offline-fallback',
  limits_ok: true,
  mpc: {
    success: true,
    solver: 'highs',
    solve_time_s: 0.019,
    peak_import_kw: 186.2,
    first_step: { p_imp_kw: 42.1, p_exp_kw: 18.4, p_ch_kw: 12.0, p_dis_kw: 0.0, soc: 0.81, tz_c: 23.4 },
  },
  feeder: {
    min_v_pu: 0.962,
    max_v_pu: 1.012,
    voltage_ok: true,
    thermal_ok: true,
    customer_nodes: 40,
  },
  gateway: {
    watchdog: 'healthy',
    protocols: FALLBACK_GATEWAY.protocols,
  },
}

async function fetchJson(path, options) {
  const response = await fetch(path, options)
  if (!response.ok) {
    throw new Error(`${path} returned ${response.status}`)
  }
  return response.json()
}

export async function loadControlRoomSnapshot() {
  try {
    const [feeder, benchmark, gateway] = await Promise.all([
      fetchJson('/api/v1/feeder/solve'),
      fetchJson('/api/v1/mpc/benchmark'),
      fetchJson('/api/v1/gateway/status'),
    ])
    return { source: 'live', feeder, benchmark, gateway }
  } catch {
    return {
      source: 'fallback',
      feeder: FALLBACK_FEEDER,
      benchmark: FALLBACK_BENCHMARK,
      gateway: FALLBACK_GATEWAY,
    }
  }
}

export async function runClosedLoopTick() {
  try {
    return await fetchJson('/api/v1/platform/step', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ publish: true }),
    })
  } catch {
    return { ...FALLBACK_STEP, source: 'fallback' }
  }
}

export async function triggerPepcoOpenAdr() {
  try {
    return await fetchJson('/api/v1/gateway/openadr-event', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ event_id: 'PEPCO-DR-1001', shed_kw: 40, active: true }),
    })
  } catch {
    return {
      source: 'fallback',
      event: { event_id: 'PEPCO-DR-1001', status: 'active', shed_kw: 40, utility: 'pepco' },
      plans: [{ event_id: 'PEPCO-DR-1001', target_kw: 40, estimated_shed_kw: 38.4, lighting_pct: 70, zone_setpoint_f: 76 }],
    }
  }
}
