import { Link } from 'react-router-dom'
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import {
  Battery,
  Building2,
  Home,
  Leaf,
  MapPin,
  Shield,
  Sun,
  Unplug,
  Zap,
  Activity,
  ArrowRight,
} from 'lucide-react'
import { useState } from 'react'
import { useMarylandMicrogrid } from '../hooks/useMarylandMicrogrid'
import { MARYLAND_SITE, MICROGRID_EVENTS } from '../lib/marylandMicrogrid'
import GridEngineeringControlRoom from './GridEngineeringControlRoom'

function MetricCard({ title, value, subtitle, icon: Icon, accent = 'text-blue-600', testId }) {
  return (
    <div className="bg-white rounded-xl p-5 border border-gray-200 shadow-sm" data-testid={testId}>
      <div className="flex items-center justify-between mb-3">
        <p className="text-sm font-medium text-gray-600">{title}</p>
        <div className="p-2 rounded-lg bg-gray-50">
          <Icon className={`w-4 h-4 ${accent}`} />
        </div>
      </div>
      <div className="text-2xl font-bold text-gray-900">{value}</div>
      <p className="text-xs text-gray-500 mt-1">{subtitle}</p>
    </div>
  )
}

function homeStatusClasses(status) {
  switch (status) {
    case 'microgrid':
      return 'bg-emerald-50 border-emerald-200 text-emerald-800'
    case 'partial':
      return 'bg-amber-50 border-amber-200 text-amber-800'
    case 'limited':
      return 'bg-orange-50 border-orange-200 text-orange-800'
    case 'offline':
      return 'bg-red-50 border-red-200 text-red-700'
    default:
      return 'bg-slate-50 border-slate-200 text-slate-700'
  }
}

function FlowNode({ title, value, tone }) {
  const tones = {
    solar: 'bg-blue-50 border-blue-200 text-blue-800',
    building: 'bg-slate-50 border-slate-200 text-slate-800',
    battery: 'bg-emerald-50 border-emerald-200 text-emerald-800',
    grid: 'bg-orange-50 border-orange-200 text-orange-800',
    homes: 'bg-green-50 border-green-200 text-green-800',
  }

  return (
    <div className={`rounded-xl border px-4 py-3 min-h-[84px] min-w-[140px] ${tones[tone]}`}>
      <div className="text-sm font-semibold text-gray-900">{title}</div>
      <div className="text-sm mt-1">{value}</div>
    </div>
  )
}

function PowerFlow({ state }) {
  return (
    <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6" data-testid="power-flow">
      <div className="flex items-center justify-between mb-4 gap-3">
        <div>
          <h3 className="text-lg font-semibold text-gray-900">Live Power Flow</h3>
          <p className="text-sm text-gray-600">Campus generation feeding the Bethesda neighborhood microgrid</p>
        </div>
        <span className="text-xs font-medium px-2 py-1 rounded-full bg-blue-50 text-blue-700">
          {state.islanded ? 'Island mode' : 'Grid-tied'}
        </span>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-5 gap-3 items-center">
        <FlowNode title="Campus Solar" value={`${state.solarKw} kW`} tone="solar" />
        <FlowNode title="Bethesda Building" value={`${state.buildingLoadKw} kW load`} tone="building" />
        <FlowNode
          title="Battery"
          value={`${state.batterySoc}% · ${Math.abs(state.batteryKw)} kW ${state.batteryKw >= 0 ? 'charging' : 'discharging'}`}
          tone="battery"
        />
        <FlowNode
          title="Pepco Grid"
          value={state.islanded ? 'Disconnected' : `${state.gridImportKw || state.gridExportKw} kW`}
          tone="grid"
        />
        <FlowNode title="MD Homes" value={`${state.neighborhoodExportKw} kW`} tone="homes" />
      </div>
    </div>
  )
}

export default function MarylandNeighborhoodPower({ embedded = false }) {
  const {
    state,
    history,
    live,
    setLive,
    hour,
    setHour,
    exportPriority,
    setExportPriority,
    event,
    simulatePeak,
    simulateOutage,
    restoreGrid,
  } = useMarylandMicrogrid()
  const [view, setView] = useState('operations')

  return (
    <div className={embedded ? 'space-y-6' : 'min-h-screen bg-gray-50'} data-testid="maryland-microgrid">
      {!embedded && (
        <div className="bg-white border-b border-gray-200">
          <div className="px-6 py-4 flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
            <div className="flex items-center gap-3">
              <div className="p-2 rounded-xl bg-gradient-to-br from-blue-600 to-emerald-600">
                <Building2 className="w-6 h-6 text-white" />
              </div>
              <div>
                <h1 className="text-xl font-bold text-gray-900">QuantumEstate</h1>
                <p className="text-sm text-gray-600">Maryland Neighborhood Power</p>
              </div>
              <div className="flex items-center gap-2 px-3 py-1 bg-green-100 rounded-full">
                <div className={`w-2 h-2 rounded-full ${live ? 'bg-green-500 animate-pulse' : 'bg-gray-400'}`} />
                <span className="text-green-700 text-sm font-medium">{live ? 'Live Data' : 'Paused'}</span>
              </div>
            </div>
            <nav className="flex flex-wrap items-center gap-3 text-sm">
              <Link to="/" className="text-gray-600 hover:text-gray-900">Home</Link>
              <Link to="/owner" className="text-gray-600 hover:text-gray-900">Owner Dashboard</Link>
              <Link to="/neighborhood" className="text-gray-600 hover:text-gray-900">Neighborhood</Link>
              <Link to="/owner/energy" className="text-gray-600 hover:text-gray-900">Energy Management</Link>
              <Link to="/demo" className="text-gray-600 hover:text-gray-900">Dashboards</Link>
            </nav>
          </div>
        </div>
      )}

      <div className={embedded ? 'space-y-6' : 'p-6 space-y-6'}>
        <div className="flex flex-col lg:flex-row lg:items-end lg:justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 text-sm text-emerald-700 font-medium mb-2">
              <MapPin className="w-4 h-4" />
              {MARYLAND_SITE.city}, {MARYLAND_SITE.county}, {MARYLAND_SITE.state}
            </div>
            <h2 className="text-2xl font-bold text-gray-900">Maryland Neighborhood Power / Microgrid</h2>
            <p className="text-gray-600 mt-1 max-w-3xl">
              {MARYLAND_SITE.campus} generates, stores, and shares surplus power with {MARYLAND_SITE.homesServed} homes
              in the {MARYLAND_SITE.neighborhood}, while staying coordinated with {MARYLAND_SITE.utility}.
            </p>
          </div>
          <div className="text-sm text-gray-500">Simulated local time {String(state.hour).padStart(2, '0')}:00</div>
        </div>

        <div className="flex flex-wrap gap-2" data-testid="neighborhood-view-tabs">
          <button
            type="button"
            data-testid="tab-operations"
            onClick={() => setView('operations')}
            className={`rounded-lg px-3 py-2 text-sm font-medium ${view === 'operations' ? 'bg-gray-900 text-white' : 'bg-white border border-gray-200 text-gray-700'}`}
          >
            Neighborhood Operations
          </button>
          <button
            type="button"
            data-testid="tab-control-room"
            onClick={() => setView('control-room')}
            className={`rounded-lg px-3 py-2 text-sm font-medium ${view === 'control-room' ? 'bg-gray-900 text-white' : 'bg-white border border-gray-200 text-gray-700'}`}
          >
            Grid Engineering Control Room
          </button>
        </div>

        {view === 'control-room' ? <GridEngineeringControlRoom /> : (
        <>

        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
          <MetricCard
            title="Building Generation"
            value={`${state.solarKw} kW`}
            subtitle="Rooftop solar on the Bethesda campus"
            icon={Sun}
            accent="text-amber-500"
            testId="metric-generation"
          />
          <MetricCard
            title="Battery Storage"
            value={`${state.batterySoc}%`}
            subtitle={`${state.batteryKw} kW ${state.batteryKw >= 0 ? 'charging' : 'discharging'} · ${state.batteryCapacityKwh} kWh`}
            icon={Battery}
            accent="text-emerald-600"
            testId="metric-battery"
          />
          <MetricCard
            title="Neighborhood Export"
            value={`${state.neighborhoodExportKw} kW`}
            subtitle={`${state.homesPowered} of ${state.homesTotal} Maryland homes receiving campus power`}
            icon={Home}
            accent="text-blue-600"
            testId="metric-export"
          />
          <MetricCard
            title="Utility Savings"
            value={`$${state.todaySavingsUsd.toLocaleString()}`}
            subtitle={`Today · $${state.monthlySavingsUsd.toLocaleString()} projected this month`}
            icon={Leaf}
            accent="text-green-600"
            testId="metric-savings"
          />
        </div>

        <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
          <div className="xl:col-span-2 space-y-6">
            <PowerFlow state={state} />

            <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-1">Generation, Load, and Neighborhood Export</h3>
              <p className="text-sm text-gray-600 mb-4">Rolling simulated dispatch for the Maryland microgrid</p>
              <div className="h-72" data-testid="microgrid-chart">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={history}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                    <XAxis dataKey="hour" stroke="#6b7280" fontSize={12} />
                    <YAxis stroke="#6b7280" fontSize={12} />
                    <Tooltip />
                    <Area type="monotone" dataKey="solar" stroke="#f59e0b" fill="#fde68a" name="Solar kW" />
                    <Area type="monotone" dataKey="load" stroke="#2563eb" fill="#bfdbfe" name="Building load kW" />
                    <Area type="monotone" dataKey="neighborhood" stroke="#059669" fill="#a7f3d0" name="Neighborhood export kW" />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          <div className="space-y-6">
            <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6" data-testid="microgrid-controls">
              <h3 className="text-lg font-semibold text-gray-900 mb-1">Dispatch Controls</h3>
              <p className="text-sm text-gray-600 mb-5">Adjust neighborhood priority and simulate Maryland grid events.</p>

              <label className="block text-sm font-medium text-gray-700 mb-2" htmlFor="sim-hour">
                Simulated Maryland hour: {String(hour).padStart(2, '0')}:00
              </label>
              <input
                id="sim-hour"
                data-testid="sim-hour"
                type="range"
                min="0"
                max="23"
                value={hour}
                onChange={(event) => setHour(Number(event.target.value))}
                className="w-full accent-blue-600 mb-4"
              />

              <label className="block text-sm font-medium text-gray-700 mb-2" htmlFor="export-priority">
                Neighborhood export priority: {exportPriority}%
              </label>
              <input
                id="export-priority"
                data-testid="export-priority"
                type="range"
                min="0"
                max="100"
                value={exportPriority}
                onChange={(event) => setExportPriority(Number(event.target.value))}
                className="w-full accent-emerald-600"
              />
              <p className="text-xs text-gray-500 mt-2 mb-5">
                Higher priority sends more surplus solar and battery support to surrounding Bethesda homes.
              </p>

              <div className="grid grid-cols-1 gap-3">
                <button
                  type="button"
                  data-testid="simulate-peak"
                  onClick={simulatePeak}
                  className={`w-full rounded-lg px-4 py-2 text-sm font-medium border transition-colors ${
                    event === MICROGRID_EVENTS.peak
                      ? 'bg-amber-600 text-white border-amber-600'
                      : 'bg-white text-amber-800 border-amber-200 hover:bg-amber-50'
                  }`}
                >
                  Simulate Maryland peak demand
                </button>
                <button
                  type="button"
                  data-testid="simulate-outage"
                  onClick={simulateOutage}
                  className={`w-full rounded-lg px-4 py-2 text-sm font-medium border transition-colors ${
                    event === MICROGRID_EVENTS.outage
                      ? 'bg-red-600 text-white border-red-600'
                      : 'bg-white text-red-700 border-red-200 hover:bg-red-50'
                  }`}
                >
                  Simulate Pepco grid outage
                </button>
                <button
                  type="button"
                  data-testid="restore-grid"
                  onClick={restoreGrid}
                  className="w-full rounded-lg px-4 py-2 text-sm font-medium border border-gray-200 text-gray-700 hover:bg-gray-50"
                >
                  Restore normal Pepco service
                </button>
                <button
                  type="button"
                  onClick={() => setLive((value) => !value)}
                  className="w-full rounded-lg px-4 py-2 text-sm font-medium bg-gray-900 text-white hover:bg-gray-800"
                >
                  {live ? 'Pause live simulation' : 'Resume live simulation'}
                </button>
              </div>
            </div>

            <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6" data-testid="resilience-card">
              <div className="flex items-center gap-2 mb-3">
                <Shield className="w-5 h-5 text-blue-600" />
                <h3 className="text-lg font-semibold text-gray-900">Grid Resilience</h3>
              </div>
              <div className="space-y-3 text-sm">
                <div className="flex items-center justify-between">
                  <span className="text-gray-600">Status</span>
                  <span className="font-medium text-gray-900" data-testid="grid-status">{state.gridStatus}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-gray-600">Backup posture</span>
                  <span className="font-medium text-gray-900">{state.resilienceLabel}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-gray-600">Island runtime</span>
                  <span className="font-medium text-gray-900">{state.resilienceHours} hours</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-gray-600">Pepco rate</span>
                  <span className="font-medium text-gray-900">${state.utilityRate.toFixed(3)}/kWh</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-gray-600">CO₂ avoided today</span>
                  <span className="font-medium text-gray-900">{state.co2AvoidedTons} tons</span>
                </div>
              </div>
              {state.islanded && (
                <div className="mt-4 flex items-start gap-2 rounded-lg bg-red-50 border border-red-100 p-3 text-sm text-red-700">
                  <Unplug className="w-4 h-4 mt-0.5" />
                  Campus is islanded. Solar and battery are covering the building first, then sharing remaining power with the neighborhood.
                </div>
              )}
              {event === MICROGRID_EVENTS.peak && (
                <div className="mt-4 flex items-start gap-2 rounded-lg bg-amber-50 border border-amber-100 p-3 text-sm text-amber-800">
                  <Zap className="w-4 h-4 mt-0.5" />
                  Maryland peak pricing is active. Extra battery discharge is supporting neighborhood homes and increasing avoided utility cost.
                </div>
              )}
            </div>
          </div>
        </div>

        <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-lg font-semibold text-gray-900">Surrounding Maryland Homes</h3>
              <p className="text-sm text-gray-600">Each home shows how much of its demand is currently covered by the campus microgrid.</p>
            </div>
            <div className="hidden md:flex items-center gap-2 text-xs text-gray-500">
              <Activity className="w-4 h-4" />
              {state.homesPowered} homes on campus power
            </div>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-3" data-testid="neighborhood-homes">
            {state.homes.map((home) => (
              <div key={home.id} className={`rounded-lg border p-3 ${homeStatusClasses(home.status)}`}>
                <div className="text-xs font-semibold">{home.address}</div>
                <div className="text-lg font-bold mt-1">{home.coverage}%</div>
                <div className="text-[11px] mt-1">{home.suppliedKw} / {home.demandKw} kW</div>
              </div>
            ))}
          </div>
        </div>

        </>
        )}

        {!embedded && view === 'operations' && (
          <div className="bg-gradient-to-r from-blue-600 to-emerald-600 rounded-xl p-6 text-white flex flex-col md:flex-row md:items-center md:justify-between gap-4">
            <div>
              <h3 className="text-xl font-bold mb-1">Open Energy Management</h3>
              <p className="text-blue-50">Review campus consumption, solar production, and neighborhood dispatch together.</p>
            </div>
            <Link
              to="/owner/energy"
              className="inline-flex items-center gap-2 bg-white text-blue-700 px-4 py-2 rounded-lg font-medium"
            >
              Energy dashboard
              <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
        )}
      </div>
    </div>
  )
}
