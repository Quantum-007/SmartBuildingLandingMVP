import { useEffect, useMemo, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { Activity, Cpu, Radio, ShieldCheck, Zap } from 'lucide-react'
import {
  loadControlRoomSnapshot,
  runClosedLoopTick,
  triggerPepcoOpenAdr,
} from '../lib/platformFallback'

function ProtocolPill({ label, healthy }) {
  return (
    <div className={`rounded-lg border px-3 py-2 text-sm ${healthy ? 'border-emerald-200 bg-emerald-50 text-emerald-800' : 'border-red-200 bg-red-50 text-red-700'}`}>
      <div className="font-medium">{label}</div>
      <div className="text-xs mt-1">{healthy ? 'HIL online' : 'Degraded'}</div>
    </div>
  )
}

export default function GridEngineeringControlRoom() {
  const [snapshot, setSnapshot] = useState(null)
  const [step, setStep] = useState(null)
  const [openAdr, setOpenAdr] = useState(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    let cancelled = false
    loadControlRoomSnapshot().then((data) => {
      if (!cancelled) setSnapshot(data)
    })
    return () => {
      cancelled = true
    }
  }, [])

  const voltageRows = useMemo(() => {
    const nodes = snapshot?.feeder?.nodes || []
    return nodes.map((node, index) => ({
      node: index + 1,
      name: node.name,
      v_pu: Number(node.v_pu),
    }))
  }, [snapshot])

  const report = snapshot?.benchmark?.report || {}
  const protocols = snapshot?.gateway?.protocols || {}

  async function handleTick() {
    setBusy(true)
    try {
      setStep(await runClosedLoopTick())
    } finally {
      setBusy(false)
    }
  }

  async function handleOpenAdr() {
    setBusy(true)
    try {
      setOpenAdr(await triggerPepcoOpenAdr())
    } finally {
      setBusy(false)
    }
  }

  if (!snapshot) {
    return (
      <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6" data-testid="grid-control-room">
        Loading grid engineering control room…
      </div>
    )
  }

  return (
    <div className="space-y-6" data-testid="grid-control-room">
      <div className="flex flex-col lg:flex-row lg:items-end lg:justify-between gap-3">
        <div>
          <h3 className="text-xl font-bold text-gray-900">Grid Engineering Control Room</h3>
          <p className="text-sm text-gray-600 mt-1">
            12.47 kV DistFlow feeder twin, HiGHS MPC dispatch, and protocol-gateway HIL health for the Maryland neighborhood.
          </p>
        </div>
        <div className="text-xs font-medium px-2 py-1 rounded-full bg-slate-100 text-slate-700" data-testid="control-room-source">
          {snapshot.source === 'live' ? 'Live backend' : 'Deterministic fallback'}
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-5" data-testid="feeder-summary">
          <div className="flex items-center gap-2 text-sm text-gray-600 mb-2"><Activity className="w-4 h-4" /> Feeder voltage</div>
          <div className="text-2xl font-bold text-gray-900">{snapshot.feeder.min_v_pu?.toFixed(3)}–{snapshot.feeder.max_v_pu?.toFixed(3)} pu</div>
          <p className="text-xs text-gray-500 mt-1">{snapshot.feeder.customer_nodes} nodes · ANSI C84.1 0.95–1.05 pu</p>
        </div>
        <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-5" data-testid="mpc-summary">
          <div className="flex items-center gap-2 text-sm text-gray-600 mb-2"><Cpu className="w-4 h-4" /> MPC vs naive</div>
          <div className="text-2xl font-bold text-gray-900">{Number(report.cost_savings_pct || 0).toFixed(1)}% cost savings</div>
          <p className="text-xs text-gray-500 mt-1">{Number(report.peak_reduction_pct || 0).toFixed(1)}% peak shaving · island {report.mpc_island_survival_h}h vs {report.naive_island_survival_h}h</p>
        </div>
        <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-5" data-testid="gateway-summary">
          <div className="flex items-center gap-2 text-sm text-gray-600 mb-2"><Radio className="w-4 h-4" /> Gateway watchdog</div>
          <div className="text-2xl font-bold text-gray-900 capitalize">{snapshot.gateway.watchdog?.state || 'unknown'}</div>
          <p className="text-xs text-gray-500 mt-1">BACnet/IP · Modbus TCP · OpenADR 2.0b · IEEE 2030.5</p>
        </div>
      </div>

      <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6" data-testid="voltage-profile">
        <h4 className="text-lg font-semibold text-gray-900 mb-1">12.47 kV Feeder Voltage Profile</h4>
        <p className="text-sm text-gray-600 mb-4">Forty Maryland neighborhood nodes against the ANSI C84.1 0.95–1.05 pu band.</p>
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={voltageRows}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
              <XAxis dataKey="node" stroke="#6b7280" fontSize={12} />
              <YAxis domain={[0.9, 1.1]} stroke="#6b7280" fontSize={12} />
              <Tooltip />
              <ReferenceLine y={0.95} stroke="#dc2626" strokeDasharray="4 4" />
              <ReferenceLine y={1.05} stroke="#dc2626" strokeDasharray="4 4" />
              <Bar dataKey="v_pu" fill="#2563eb" name="Voltage pu" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6" data-testid="mpc-benchmark-card">
          <h4 className="text-lg font-semibold text-gray-900 mb-4">HiGHS MPC Dispatch vs Naive</h4>
          <div className="space-y-3 text-sm">
            <div className="flex justify-between"><span className="text-gray-600">Cost savings</span><span className="font-medium">{Number(report.cost_savings_pct || 0).toFixed(2)}%</span></div>
            <div className="flex justify-between"><span className="text-gray-600">Peak shaving</span><span className="font-medium">{Number(report.peak_reduction_pct || 0).toFixed(2)}%</span></div>
            <div className="flex justify-between"><span className="text-gray-600">MPC 24h cost</span><span className="font-medium">${Number(report.mpc_cost_usd || 0).toFixed(2)}</span></div>
            <div className="flex justify-between"><span className="text-gray-600">Naive 24h cost</span><span className="font-medium">${Number(report.naive_cost_usd || 0).toFixed(2)}</span></div>
            <div className="flex justify-between"><span className="text-gray-600">MPC island survival</span><span className="font-medium">{report.mpc_island_survival_h} h</span></div>
            <div className="flex justify-between"><span className="text-gray-600">Naive island survival</span><span className="font-medium">{report.naive_island_survival_h} h</span></div>
            <div className="flex justify-between"><span className="text-gray-600">MPC solve time</span><span className="font-medium">{(Number(report.mpc_solve_time_s || 0) * 1000).toFixed(1)} ms</span></div>
          </div>
        </div>

        <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6" data-testid="hil-health">
          <h4 className="text-lg font-semibold text-gray-900 mb-4">Protocol Gateway HIL Health</h4>
          <div className="grid grid-cols-2 gap-3 mb-4">
            <ProtocolPill label="BACnet/IP" healthy={Boolean(protocols.bacnet_ip)} />
            <ProtocolPill label="Modbus TCP" healthy={Boolean(protocols.modbus_tcp)} />
            <ProtocolPill label="OpenADR 2.0b" healthy={Boolean(protocols.openadr_2_0b)} />
            <ProtocolPill label="IEEE 2030.5" healthy={Boolean(protocols.ieee_2030_5)} />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <button
              type="button"
              data-testid="run-closed-loop-tick"
              disabled={busy}
              onClick={handleTick}
              className="rounded-lg bg-gray-900 text-white px-4 py-2 text-sm font-medium hover:bg-gray-800 disabled:opacity-60"
            >
              Run Closed-Loop Tick
            </button>
            <button
              type="button"
              data-testid="trigger-openadr"
              disabled={busy}
              onClick={handleOpenAdr}
              className="rounded-lg border border-amber-200 bg-amber-50 text-amber-900 px-4 py-2 text-sm font-medium hover:bg-amber-100 disabled:opacity-60"
            >
              Trigger Pepco OpenADR Event
            </button>
          </div>
          {step && (
            <div className="mt-4 rounded-lg bg-slate-50 border border-slate-200 p-3 text-sm" data-testid="closed-loop-result">
              <div className="flex items-center gap-2 font-medium text-gray-900"><ShieldCheck className="w-4 h-4" /> Tick {step.tick} · {step.limits_ok ? 'limits held' : 'limit excursion'}</div>
              <div className="text-gray-600 mt-1">MPC {step.mpc?.solver} · feeder {step.feeder?.min_v_pu}–{step.feeder?.max_v_pu} pu · watchdog {step.gateway?.watchdog}</div>
            </div>
          )}
          {openAdr && (
            <div className="mt-3 rounded-lg bg-amber-50 border border-amber-100 p-3 text-sm text-amber-900" data-testid="openadr-result">
              <div className="flex items-center gap-2 font-medium"><Zap className="w-4 h-4" /> {openAdr.event?.event_id} · {openAdr.event?.shed_kw} kW shed</div>
              <div className="mt-1">{(openAdr.plans || []).length} load-shed plan(s) applied on the HIL plant.</div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
