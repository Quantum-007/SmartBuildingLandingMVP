import { describe, it, expect, vi, beforeEach } from 'vitest'
import {
  computeRoi,
  loadRoiEstimate,
  normalizeRoiInputs,
} from '../lib/roiCalculator'

describe('Maryland ROI calculator', () => {
  it('returns campus defaults with positive savings and payback', () => {
    const result = computeRoi()
    expect(result.inputs.utility).toBe('pepco')
    expect(result.inputs.building_sqft).toBe(285000)
    expect(result.annual_savings_usd).toBeGreaterThan(0)
    expect(result.payback_years).toBeGreaterThan(0)
    expect(result.peak_reduction_kw).toBeGreaterThan(0)
    expect(result.outage_survival_hours).toBeGreaterThan(0)
  })

  it('raises annual savings when solar capacity increases', () => {
    const small = computeRoi({ solarKw: 80, batteryKwh: 200, homesPowered: 12, buildingSqFt: 90000 })
    const large = computeRoi({ solarKw: 320, batteryKwh: 200, homesPowered: 12, buildingSqFt: 90000 })
    expect(large.annual_savings_usd).toBeGreaterThan(small.annual_savings_usd)
    expect(large.solar_generation_kwh).toBeGreaterThan(small.solar_generation_kwh)
  })

  it('extends outage survival when battery capacity increases', () => {
    const small = computeRoi({ batteryKwh: 200, homesPowered: 20 })
    const large = computeRoi({ batteryKwh: 1600, homesPowered: 20 })
    expect(large.outage_survival_hours).toBeGreaterThan(small.outage_survival_hours)
  })

  it('supports every Maryland utility in the product selector', () => {
    for (const utility of ['pepco', 'bge', 'delmarva', 'potomac_edison', 'smeco']) {
      const result = computeRoi({ utility })
      expect(result.inputs.utility).toBe(utility)
      expect(result.annual_savings_usd).toBeGreaterThan(0)
    }
  })

  it('clamps out-of-range sizing inputs', () => {
    const inputs = normalizeRoiInputs({
      buildingSqFt: 10,
      solarKw: 9000,
      batteryKwh: -20,
      homesPowered: 400,
    })
    expect(inputs.buildingSqFt).toBe(5000)
    expect(inputs.solarKw).toBe(2000)
    expect(inputs.batteryKwh).toBe(0)
    expect(inputs.homesPowered).toBe(80)
  })
})

describe('loadRoiEstimate', () => {
  beforeEach(() => {
    vi.unstubAllGlobals()
  })

  it('uses the live backend payload when the ROI API responds', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => ({
      ok: true,
      json: async () => ({
        success: true,
        annual_savings_usd: 123456,
        payback_years: 4.2,
        peak_reduction_kw: 88,
        peak_reduction_pct: 12,
        outage_survival_hours: 9.5,
        annual_load_kwh: 1,
        solar_generation_kwh: 1,
        neighborhood_export_kwh: 1,
        capex_usd: 1,
        inputs: { utility: 'bge' },
      }),
    })))

    const result = await loadRoiEstimate({ utility: 'bge' })
    expect(result.source).toBe('live')
    expect(result.annual_savings_usd).toBe(123456)
    expect(fetch).toHaveBeenCalledWith(expect.stringContaining('/api/v1/platform/roi?'))
  })

  it('falls back to deterministic math when the API is offline', async () => {
    vi.stubGlobal('fetch', vi.fn(() => Promise.reject(new Error('offline'))))
    const result = await loadRoiEstimate({ utility: 'smeco', solarKw: 200 })
    expect(result.source).toBe('fallback')
    expect(result.inputs.utility).toBe('smeco')
    expect(result.annual_savings_usd).toBeGreaterThan(0)
  })
})
