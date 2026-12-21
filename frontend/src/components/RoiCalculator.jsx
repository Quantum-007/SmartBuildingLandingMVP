import { useEffect, useMemo, useState } from 'react'
import {
  ROI_DEFAULTS,
  ROI_LIMITS,
  ROI_UTILITIES,
  computeRoi,
  formatUsd,
  loadRoiEstimate,
} from '../lib/roiCalculator'

function Field({ id, label, children }) {
  return (
    <label className="block" htmlFor={id}>
      <span className="block text-sm font-medium text-gray-700 mb-2">{label}</span>
      {children}
    </label>
  )
}

export default function RoiCalculator() {
  const [inputs, setInputs] = useState(ROI_DEFAULTS)
  const localResult = useMemo(() => computeRoi(inputs), [inputs])
  const [result, setResult] = useState(localResult)
  const [source, setSource] = useState('fallback')
  const [pending, setPending] = useState(false)

  useEffect(() => {
    setResult(localResult)
    setSource('fallback')
    let cancelled = false
    const handle = setTimeout(async () => {
      setPending(true)
      const live = await loadRoiEstimate(inputs)
      if (!cancelled) {
        setResult(live)
        setSource(live.source === 'live' ? 'live' : 'fallback')
        setPending(false)
      }
    }, 180)
    return () => {
      cancelled = true
      clearTimeout(handle)
    }
  }, [inputs, localResult])

  function update(field, value) {
    setInputs((current) => ({ ...current, [field]: value }))
  }

  return (
    <div className="rounded-2xl border border-gray-200 bg-white p-6 md:p-8" data-testid="roi-calculator">
      <div className="flex flex-col md:flex-row md:items-end md:justify-between gap-3 mb-6">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">Maryland ROI & Microgrid Sizing Calculator</h2>
          <p className="text-gray-600 mt-2 max-w-2xl">
            Size solar, storage, and neighborhood export against Pepco MD, BGE, Delmarva, Potomac Edison, or SMECO planning tariffs.
          </p>
        </div>
        <p className="text-sm text-gray-500" data-testid="roi-source">
          {pending ? 'Updating…' : source === 'live' ? 'Live backend API' : 'Deterministic math fallback'}
        </p>
      </div>

      <div className="grid lg:grid-cols-2 gap-8">
        <div className="space-y-5">
          <Field id="roi-utility" label="Maryland utility">
            <select
              id="roi-utility"
              data-testid="roi-utility"
              className="w-full rounded-lg border border-gray-300 px-3 py-2 bg-white"
              value={inputs.utility}
              onChange={(event) => update('utility', event.target.value)}
            >
              {ROI_UTILITIES.map((utility) => (
                <option key={utility.id} value={utility.id}>
                  {utility.name}
                </option>
              ))}
            </select>
          </Field>

          <Field id="roi-sqft" label={`Building size · ${Number(inputs.buildingSqFt).toLocaleString()} sq ft`}>
            <input
              id="roi-sqft"
              data-testid="roi-sqft"
              type="range"
              min={ROI_LIMITS.buildingSqFt.min}
              max={ROI_LIMITS.buildingSqFt.max}
              step={5000}
              value={inputs.buildingSqFt}
              onChange={(event) => update('buildingSqFt', Number(event.target.value))}
              className="w-full"
            />
          </Field>

          <Field id="roi-solar" label={`Solar capacity · ${inputs.solarKw} kW`}>
            <input
              id="roi-solar"
              data-testid="roi-solar"
              type="range"
              min={ROI_LIMITS.solarKw.min}
              max={ROI_LIMITS.solarKw.max}
              step={10}
              value={inputs.solarKw}
              onChange={(event) => update('solarKw', Number(event.target.value))}
              className="w-full"
            />
          </Field>

          <Field id="roi-battery" label={`Battery storage · ${inputs.batteryKwh} kWh`}>
            <input
              id="roi-battery"
              data-testid="roi-battery"
              type="range"
              min={ROI_LIMITS.batteryKwh.min}
              max={ROI_LIMITS.batteryKwh.max}
              step={50}
              value={inputs.batteryKwh}
              onChange={(event) => update('batteryKwh', Number(event.target.value))}
              className="w-full"
            />
          </Field>

          <Field id="roi-homes" label={`Neighborhood homes powered · ${inputs.homesPowered}`}>
            <input
              id="roi-homes"
              data-testid="roi-homes"
              type="range"
              min={ROI_LIMITS.homesPowered.min}
              max={ROI_LIMITS.homesPowered.max}
              step={1}
              value={inputs.homesPowered}
              onChange={(event) => update('homesPowered', Number(event.target.value))}
              className="w-full"
            />
          </Field>
        </div>

        <div className="grid sm:grid-cols-2 gap-4">
          <div className="rounded-xl bg-emerald-50 border border-emerald-100 p-4" data-testid="roi-annual-savings">
            <p className="text-sm text-emerald-800">Annual savings</p>
            <p className="text-2xl font-bold text-emerald-950 mt-1">{formatUsd(result.annual_savings_usd)}</p>
          </div>
          <div className="rounded-xl bg-blue-50 border border-blue-100 p-4" data-testid="roi-payback">
            <p className="text-sm text-blue-800">Payback period</p>
            <p className="text-2xl font-bold text-blue-950 mt-1">
              {result.payback_years == null ? '—' : `${result.payback_years.toFixed(1)} yr`}
            </p>
          </div>
          <div className="rounded-xl bg-amber-50 border border-amber-100 p-4" data-testid="roi-peak-reduction">
            <p className="text-sm text-amber-800">Peak demand reduction</p>
            <p className="text-2xl font-bold text-amber-950 mt-1">{result.peak_reduction_kw.toFixed(1)} kW</p>
            <p className="text-xs text-amber-700 mt-1">{result.peak_reduction_pct.toFixed(1)}% of modeled peak</p>
          </div>
          <div className="rounded-xl bg-slate-50 border border-slate-200 p-4" data-testid="roi-outage-hours">
            <p className="text-sm text-slate-700">Outage survival</p>
            <p className="text-2xl font-bold text-slate-950 mt-1">{result.outage_survival_hours.toFixed(1)} h</p>
            <p className="text-xs text-slate-500 mt-1">Battery plus outage-day solar on critical load</p>
          </div>
          <div className="sm:col-span-2 rounded-xl border border-gray-200 p-4 text-sm text-gray-600">
            Modeled campus load {Math.round(result.annual_load_kwh).toLocaleString()} kWh/year · solar yield{' '}
            {Math.round(result.solar_generation_kwh).toLocaleString()} kWh/year · neighborhood export{' '}
            {Math.round(result.neighborhood_export_kwh).toLocaleString()} kWh/year · installed cost {formatUsd(result.capex_usd)}.
          </div>
        </div>
      </div>
    </div>
  )
}
