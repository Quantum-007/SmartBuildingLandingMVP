export const ROI_UTILITIES = [
  {
    id: 'pepco',
    name: 'Pepco MD',
    territory: "Montgomery County and Prince George's County, Maryland",
    commercialRate: 0.155,
    residentialRate: 0.205,
    commodityRate: 0.1071,
    demandRate: 10.575,
  },
  {
    id: 'bge',
    name: 'BGE',
    territory: 'Baltimore City and central Maryland',
    commercialRate: 0.1465,
    residentialRate: 0.17,
    commodityRate: 0.096,
    demandRate: 10.0,
  },
  {
    id: 'delmarva',
    name: 'Delmarva',
    territory: 'Eastern Shore of Maryland',
    commercialRate: 0.141,
    residentialRate: 0.17,
    commodityRate: 0.099,
    demandRate: 9.35,
  },
  {
    id: 'potomac_edison',
    name: 'Potomac Edison',
    territory: 'Western Maryland',
    commercialRate: 0.1345,
    residentialRate: 0.155,
    commodityRate: 0.0905,
    demandRate: 8.75,
  },
  {
    id: 'smeco',
    name: 'SMECO',
    territory: 'Southern Maryland',
    commercialRate: 0.13,
    residentialRate: 0.15,
    commodityRate: 0.0885,
    demandRate: 8.35,
  },
]

export const ROI_DEFAULTS = {
  utility: 'pepco',
  buildingSqFt: 285000,
  solarKw: 450,
  batteryKwh: 800,
  homesPowered: 36,
}

export const ROI_LIMITS = {
  buildingSqFt: { min: 5000, max: 750000 },
  solarKw: { min: 0, max: 2000 },
  batteryKwh: { min: 0, max: 8000 },
  homesPowered: { min: 0, max: 80 },
}

const SOLAR_YIELD_KWH_PER_KW = 1320
const BUILDING_KWH_PER_SQFT = 16.5
const BUILDING_W_PER_SQFT = 4.2
const HOME_ANNUAL_KWH = 11800
const HOME_CRITICAL_KW = 1.2
const COMMUNITY_SHARE = 0.12
const SOLAR_CAPEX = 2200
const BATTERY_CAPEX = 650
const CONTROLS_BASE = 45000
const HOME_INTERCONNECT = 800
const USABLE_DOD = 0.85
const BATTERY_C_RATE = 0.5
const SELF_CONSUMPTION = 0.78
const BUILDING_SOLAR_COVER = 0.72
const NEIGHBOR_COVER = 0.35
const PEAK_SHAVE_FRACTION = 0.18
const MPC_UPLIFT = 0.12
const CAMPUS_SQFT = 285000
const CAMPUS_CRITICAL_KW = 95
const MIN_CRITICAL_KW = 25
const OUTAGE_SOLAR_HOURS = 3.8
const MAX_SOLAR_SUPPORT_HOURS = 8

function clamp(value, min, max) {
  return Math.min(max, Math.max(min, value))
}

function round(value, digits = 2) {
  const factor = 10 ** digits
  return Math.round(value * factor) / factor
}

export function getUtility(utilityId) {
  const key = String(utilityId || 'pepco').toLowerCase().replace(/[\s-]+/g, '_')
  const aliases = {
    pepco: 'pepco',
    pepco_md: 'pepco',
    bge: 'bge',
    baltimore_gas_and_electric: 'bge',
    delmarva: 'delmarva',
    delmarva_power: 'delmarva',
    potomac_edison: 'potomac_edison',
    firstenergy: 'potomac_edison',
    smeco: 'smeco',
  }
  const resolved = aliases[key] || key
  const utility = ROI_UTILITIES.find((item) => item.id === resolved)
  if (!utility) {
    throw new Error(`Unknown Maryland utility: ${utilityId}`)
  }
  return utility
}

export function normalizeRoiInputs(raw = {}) {
  const utility = getUtility(raw.utility || raw.utility_id || ROI_DEFAULTS.utility)
  return {
    utility: utility.id,
    utilityName: utility.name,
    territory: utility.territory,
    buildingSqFt: clamp(Number(raw.buildingSqFt ?? raw.building_sqft ?? ROI_DEFAULTS.buildingSqFt), ROI_LIMITS.buildingSqFt.min, ROI_LIMITS.buildingSqFt.max),
    solarKw: clamp(Number(raw.solarKw ?? raw.solar_kw ?? ROI_DEFAULTS.solarKw), ROI_LIMITS.solarKw.min, ROI_LIMITS.solarKw.max),
    batteryKwh: clamp(Number(raw.batteryKwh ?? raw.battery_kwh ?? ROI_DEFAULTS.batteryKwh), ROI_LIMITS.batteryKwh.min, ROI_LIMITS.batteryKwh.max),
    homesPowered: Math.round(clamp(Number(raw.homesPowered ?? raw.homes ?? ROI_DEFAULTS.homesPowered), ROI_LIMITS.homesPowered.min, ROI_LIMITS.homesPowered.max)),
    rates: utility,
  }
}

export function computeRoi(rawInputs = {}) {
  const inputs = normalizeRoiInputs(rawInputs)
  const annualLoadKwh = inputs.buildingSqFt * BUILDING_KWH_PER_SQFT
  const peakKw = (inputs.buildingSqFt * BUILDING_W_PER_SQFT) / 1000
  const solarKwh = inputs.solarKw * SOLAR_YIELD_KWH_PER_KW
  const selfConsumedKwh = Math.min(solarKwh * SELF_CONSUMPTION, annualLoadKwh * BUILDING_SOLAR_COVER)
  const surplusKwh = Math.max(0, solarKwh - selfConsumedKwh)
  const neighborhoodKwh = Math.min(surplusKwh, inputs.homesPowered * HOME_ANNUAL_KWH * NEIGHBOR_COVER)
  const remainingExportKwh = Math.max(0, surplusKwh - neighborhoodKwh)

  const energySavings =
    selfConsumedKwh * inputs.rates.commercialRate +
    neighborhoodKwh * Math.max(0, inputs.rates.residentialRate - COMMUNITY_SHARE) +
    remainingExportKwh * inputs.rates.commodityRate

  const batteryKw = inputs.batteryKwh * BATTERY_C_RATE
  const peakReductionKw = Math.max(0, Math.min(peakKw * PEAK_SHAVE_FRACTION, batteryKw, inputs.solarKw * 0.4))
  const demandSavings = peakReductionKw * inputs.rates.demandRate * 12
  const remainingGridKwh = Math.max(0, annualLoadKwh - selfConsumedKwh)
  const mpcUplift = remainingGridKwh * inputs.rates.commercialRate * MPC_UPLIFT
  const annualSavings = energySavings + demandSavings + mpcUplift

  const capex =
    inputs.solarKw * SOLAR_CAPEX +
    inputs.batteryKwh * BATTERY_CAPEX +
    CONTROLS_BASE +
    inputs.homesPowered * HOME_INTERCONNECT
  const paybackYears = annualSavings > 0 ? capex / annualSavings : null

  const criticalKw = Math.max(MIN_CRITICAL_KW, CAMPUS_CRITICAL_KW * (inputs.buildingSqFt / CAMPUS_SQFT))
  const islandLoadKw = criticalKw + inputs.homesPowered * HOME_CRITICAL_KW
  const solarSupportKwh = Math.min(inputs.solarKw * OUTAGE_SOLAR_HOURS, islandLoadKw * MAX_SOLAR_SUPPORT_HOURS)
  const outageHours = islandLoadKw > 0 ? (inputs.batteryKwh * USABLE_DOD + solarSupportKwh) / islandLoadKw : 0
  const peakReductionPct = peakKw > 0 ? (peakReductionKw / peakKw) * 100 : 0

  return {
    success: true,
    source: 'fallback',
    inputs: {
      utility: inputs.utility,
      utility_name: inputs.utilityName,
      territory: inputs.territory,
      building_sqft: round(inputs.buildingSqFt, 1),
      solar_kw: round(inputs.solarKw, 2),
      battery_kwh: round(inputs.batteryKwh, 2),
      homes: inputs.homesPowered,
    },
    rates: {
      commercial_usd_per_kwh: inputs.rates.commercialRate,
      residential_usd_per_kwh: inputs.rates.residentialRate,
      commodity_usd_per_kwh: inputs.rates.commodityRate,
      demand_usd_per_kw_month: inputs.rates.demandRate,
      community_share_usd_per_kwh: COMMUNITY_SHARE,
    },
    annual_load_kwh: round(annualLoadKwh, 1),
    solar_generation_kwh: round(solarKwh, 1),
    self_consumed_kwh: round(selfConsumedKwh, 1),
    neighborhood_export_kwh: round(neighborhoodKwh, 1),
    annual_savings_usd: round(annualSavings, 2),
    energy_savings_usd: round(energySavings, 2),
    demand_savings_usd: round(demandSavings, 2),
    mpc_uplift_usd: round(mpcUplift, 2),
    capex_usd: round(capex, 2),
    payback_years: paybackYears == null ? null : round(paybackYears, 2),
    peak_kw: round(peakKw, 2),
    peak_reduction_kw: round(peakReductionKw, 2),
    peak_reduction_pct: round(peakReductionPct, 2),
    outage_survival_hours: round(outageHours, 2),
  }
}

export function formatUsd(value) {
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    maximumFractionDigits: 0,
  }).format(value || 0)
}

export async function loadRoiEstimate(rawInputs = {}) {
  const fallback = computeRoi(rawInputs)
  const params = new URLSearchParams({
    utility: fallback.inputs.utility,
    building_sqft: String(fallback.inputs.building_sqft),
    solar_kw: String(fallback.inputs.solar_kw),
    battery_kwh: String(fallback.inputs.battery_kwh),
    homes: String(fallback.inputs.homes),
  })

  try {
    const response = await fetch(`/api/v1/platform/roi?${params.toString()}`)
    if (!response.ok) {
      throw new Error(`ROI API returned ${response.status}`)
    }
    const payload = await response.json()
    if (!payload || payload.success === false || payload.annual_savings_usd == null) {
      throw new Error('ROI API payload was incomplete')
    }
    return { ...payload, source: 'live' }
  } catch {
    return fallback
  }
}
