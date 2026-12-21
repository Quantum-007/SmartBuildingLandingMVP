import {
  FALLBACK_BENCHMARK,
  FALLBACK_FEEDER,
  FALLBACK_GATEWAY,
  FALLBACK_STEP,
} from './platformFallback'

export const API_EXPLORER_ENDPOINTS = [
  {
    id: 'mpc-benchmark',
    method: 'GET',
    path: '/api/v1/mpc/benchmark',
    title: 'MPC benchmark',
    description: 'Pepco summer heatwave MPC versus naive cost, peak, island survival, and HiGHS solve time.',
    fallback: FALLBACK_BENCHMARK,
  },
  {
    id: 'feeder-solve',
    method: 'GET',
    path: '/api/v1/feeder/solve',
    title: 'Feeder DistFlow solve',
    description: '12.47 kV feeder snapshot with 40 neighborhood node voltages and transformer thermal state.',
    fallback: FALLBACK_FEEDER,
  },
  {
    id: 'gateway-status',
    method: 'GET',
    path: '/api/v1/gateway/status',
    title: 'Protocol gateway status',
    description: 'HIL protocol health for BACnet/IP, Modbus TCP, OpenADR 2.0b, and IEEE 2030.5.',
    fallback: FALLBACK_GATEWAY,
  },
  {
    id: 'platform-step',
    method: 'POST',
    path: '/api/v1/platform/step',
    title: 'Closed-loop platform step',
    description: 'One HIL → MPC → feeder limits → signed telemetry tick.',
    body: { publish: true, hours: 4 },
    fallback: FALLBACK_STEP,
  },
]

export function formatJson(value) {
  try {
    return JSON.stringify(value, null, 2)
  } catch {
    return String(value)
  }
}

export async function executeExplorerRequest(endpoint) {
  const started = typeof performance !== 'undefined' ? performance.now() : Date.now()
  const options = {
    method: endpoint.method,
    headers: { Accept: 'application/json' },
  }
  if (endpoint.method !== 'GET' && endpoint.body) {
    options.headers['Content-Type'] = 'application/json'
    options.body = JSON.stringify(endpoint.body)
  }

  try {
    const response = await fetch(endpoint.path, options)
    const text = await response.text()
    let body
    try {
      body = text ? JSON.parse(text) : {}
    } catch {
      body = { raw: text }
    }
    const latencyMs = Math.round((typeof performance !== 'undefined' ? performance.now() : Date.now()) - started)
    return {
      ok: response.ok,
      status: response.status,
      latencyMs,
      source: 'live',
      body,
    }
  } catch {
    const latencyMs = Math.round((typeof performance !== 'undefined' ? performance.now() : Date.now()) - started)
    return {
      ok: false,
      status: 0,
      latencyMs,
      source: 'fallback',
      body: {
        success: false,
        error: 'Live API unavailable',
        fallback: endpoint.fallback,
      },
    }
  }
}
