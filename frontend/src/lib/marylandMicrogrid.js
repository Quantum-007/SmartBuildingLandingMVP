export const MARYLAND_SITE = {
  campus: 'QuantumEstate Bethesda Campus',
  neighborhood: 'Bradley Boulevard District',
  city: 'Bethesda',
  county: 'Montgomery County',
  state: 'Maryland',
  utility: 'Pepco',
  homesServed: 36,
}

export const MICROGRID_EVENTS = {
  normal: 'normal',
  peak: 'peak',
  outage: 'outage',
}

const STREETS = [
  'Maple Ave',
  'Cedar Lane',
  'Wilson Lane',
  'Bradley Blvd',
  'Sonoma Rd',
  'Huntington Pkwy',
]

export const MARYLAND_HOMES = Array.from({ length: MARYLAND_SITE.homesServed }, (_, index) => ({
  id: index + 1,
  address: `${12 + index * 2} ${STREETS[index % STREETS.length]}`,
  residents: 2 + (index % 4),
  peakKw: 2.8 + (index % 5) * 0.35,
}))

const SOLAR_PEAK_KW = 420
const BATTERY_CAPACITY_KWH = 1200
const PEPCO_RETAIL_RATE = 0.168
const PEPCO_PEAK_RATE = 0.274
const COMMUNITY_CREDIT_RATE = 0.092

function clamp(value, min, max) {
  return Math.min(max, Math.max(min, value))
}

function round(value, digits = 1) {
  const factor = 10 ** digits
  return Math.round(value * factor) / factor
}

export function solarGenerationKw(hour, cloudCover = 0.08) {
  if (hour < 6 || hour > 20) return 0
  const curve = Math.exp(-(((hour - 13) / 4.15) ** 2))
  return SOLAR_PEAK_KW * curve * (1 - cloudCover)
}

export function buildingLoadKw(hour, event = MICROGRID_EVENTS.normal) {
  const occupied = hour >= 7 && hour <= 19
  const base = occupied ? 248 : 142
  const evening = hour >= 17 && hour <= 21 ? 28 : 0
  const peakBoost = event === MICROGRID_EVENTS.peak ? 1.16 : 1
  return (base + evening) * peakBoost
}

export function neighborhoodDemandKw(hour, event = MICROGRID_EVENTS.normal) {
  const morning = hour >= 6 && hour <= 9 ? 1.18 : 1
  const evening = hour >= 16 && hour <= 21 ? 1.32 : 1
  const overnight = hour < 6 || hour > 22 ? 0.62 : 1
  const peakBoost = event === MICROGRID_EVENTS.peak ? 1.45 : 1
  const perHome = 2.35 * morning * evening * overnight * peakBoost
  return perHome * MARYLAND_HOMES.length
}

export function pepcoRate(event = MICROGRID_EVENTS.normal) {
  return event === MICROGRID_EVENTS.peak ? PEPCO_PEAK_RATE : PEPCO_RETAIL_RATE
}

export function computeMicrogridState({
  hour = 14,
  exportPriority = 60,
  event = MICROGRID_EVENTS.normal,
  batterySoc = 78,
  tick = 0,
} = {}) {
  const wobble = Math.sin(tick / 3) * 4.5
  const solarKw = Math.max(0, solarGenerationKw(hour) + wobble)
  const loadKw = Math.max(80, buildingLoadKw(hour, event) + wobble * 0.35)
  const neighborhoodLoadKw = neighborhoodDemandKw(hour, event)
  const priority = clamp(exportPriority, 0, 100) / 100
  const rate = pepcoRate(event)
  const islanded = event === MICROGRID_EVENTS.outage

  const buildingSurplusKw = Math.max(0, solarKw - loadKw)
  const buildingDeficitKw = Math.max(0, loadKw - solarKw)

  let batteryKw = 0
  let nextSoc = batterySoc
  let gridImportKw = 0
  let gridExportKw = 0
  let neighborhoodExportKw = 0
  let buildingServedKw = Math.min(loadKw, solarKw)

  if (islanded) {
    const dischargeHeadroomKw = (batterySoc / 100) * 280
    const batterySupportKw = Math.min(buildingDeficitKw + neighborhoodLoadKw * priority, dischargeHeadroomKw)
    batteryKw = -batterySupportKw
    const availableKw = solarKw + batterySupportKw
    buildingServedKw = Math.min(loadKw, availableKw)
    const leftoverKw = Math.max(0, availableKw - buildingServedKw)
    neighborhoodExportKw = Math.min(neighborhoodLoadKw, leftoverKw)
    nextSoc = clamp(batterySoc - (batterySupportKw / BATTERY_CAPACITY_KWH) * 100 * 0.18, 8, 100)
  } else {
    if (buildingDeficitKw > 0) {
      const dischargeKw = Math.min(buildingDeficitKw, (batterySoc / 100) * 90)
      batteryKw = -dischargeKw
      buildingServedKw = Math.min(loadKw, solarKw + dischargeKw)
      gridImportKw = Math.max(0, loadKw - buildingServedKw)
      nextSoc = clamp(batterySoc - (dischargeKw / BATTERY_CAPACITY_KWH) * 100 * 0.12, 12, 100)
    } else {
      const reservedForNeighborhood = buildingSurplusKw * priority
      neighborhoodExportKw = Math.min(neighborhoodLoadKw, reservedForNeighborhood)
      const remainingSurplus = Math.max(0, buildingSurplusKw - neighborhoodExportKw)
      const chargeKw = Math.min(remainingSurplus * 0.55, (100 - batterySoc) * 4.2)
      batteryKw = chargeKw
      gridExportKw = Math.max(0, remainingSurplus - chargeKw)
      nextSoc = clamp(batterySoc + (chargeKw / BATTERY_CAPACITY_KWH) * 100 * 0.12, 12, 98)
    }

    if (event === MICROGRID_EVENTS.peak && batterySoc > 35) {
      const peakSupportKw = Math.min(neighborhoodLoadKw * 0.22 * priority, (batterySoc / 100) * 90)
      batteryKw -= peakSupportKw
      neighborhoodExportKw = Math.min(neighborhoodLoadKw, neighborhoodExportKw + peakSupportKw)
      nextSoc = clamp(nextSoc - (peakSupportKw / BATTERY_CAPACITY_KWH) * 100 * 0.1, 12, 98)
    }
  }

  const homesPowered = Math.min(
    MARYLAND_HOMES.length,
    Math.round((neighborhoodExportKw / Math.max(neighborhoodLoadKw, 1)) * MARYLAND_HOMES.length)
  )
  const homes = MARYLAND_HOMES.map((home, index) => {
    const share = neighborhoodExportKw / MARYLAND_HOMES.length
    const demand = home.peakKw * (neighborhoodLoadKw / (2.35 * MARYLAND_HOMES.length))
    const supplied = Math.min(demand, share * (0.82 + ((index + tick) % 5) * 0.04))
    const coverage = demand === 0 ? 0 : supplied / demand
    let status = 'grid'
    if (islanded && coverage < 0.2) status = 'offline'
    else if (coverage >= 0.85) status = 'microgrid'
    else if (coverage >= 0.35) status = 'partial'
    else if (islanded) status = 'limited'
    return {
      ...home,
      demandKw: round(demand, 2),
      suppliedKw: round(supplied, 2),
      coverage: round(coverage * 100, 0),
      status,
    }
  })

  const buildingSelfConsumedKw = Math.min(solarKw, loadKw)
  const buildingSavingsUsd = (buildingSelfConsumedKw * rate) / 12
  const neighborhoodReliefUsd = (neighborhoodExportKw * (rate - COMMUNITY_CREDIT_RATE)) / 12
  const exportRevenueUsd = (gridExportKw * COMMUNITY_CREDIT_RATE) / 12
  const hourlySavingsUsd = buildingSavingsUsd + neighborhoodReliefUsd + exportRevenueUsd
  const resilienceHours = islanded
    ? round(((nextSoc / 100) * BATTERY_CAPACITY_KWH) / Math.max(loadKw + neighborhoodExportKw, 1), 1)
    : round(((batterySoc / 100) * BATTERY_CAPACITY_KWH) / Math.max(loadKw, 1), 1)

  let gridStatus = 'Grid-tied · Pepco'
  let resilienceLabel = 'Backup ready'
  if (event === MICROGRID_EVENTS.peak) {
    gridStatus = 'Pepco peak demand'
    resilienceLabel = 'Peak support active'
  }
  if (islanded) {
    gridStatus = 'Islanded · Pepco outage'
    resilienceLabel = nextSoc > 25 ? 'Neighborhood backup holding' : 'Reserve critical'
  }

  return {
    hour,
    event,
    exportPriority: clamp(exportPriority, 0, 100),
    solarKw: round(solarKw),
    buildingLoadKw: round(loadKw),
    buildingServedKw: round(buildingServedKw),
    batterySoc: round(nextSoc, 1),
    batteryKw: round(batteryKw),
    batteryCapacityKwh: BATTERY_CAPACITY_KWH,
    neighborhoodLoadKw: round(neighborhoodLoadKw),
    neighborhoodExportKw: round(neighborhoodExportKw),
    gridImportKw: round(gridImportKw),
    gridExportKw: round(gridExportKw),
    homesPowered,
    homesTotal: MARYLAND_HOMES.length,
    homes,
    utilityRate: rate,
    hourlySavingsUsd: round(hourlySavingsUsd, 2),
    todaySavingsUsd: round(hourlySavingsUsd * Math.max(hour, 1), 0),
    monthlySavingsUsd: round(hourlySavingsUsd * 11.4 * 30, 0),
    resilienceHours,
    gridStatus,
    resilienceLabel,
    islanded,
    co2AvoidedTons: round((buildingSelfConsumedKw + neighborhoodExportKw) * 0.000385 * Math.max(hour, 1), 2),
  }
}

export function buildHistory(state, points = 12) {
  return Array.from({ length: points }, (_, index) => {
    const hour = (state.hour - (points - 1 - index) + 24) % 24
    const snapshot = computeMicrogridState({
      hour,
      exportPriority: state.exportPriority,
      event: state.event,
      batterySoc: state.batterySoc,
      tick: index,
    })
    return {
      hour: `${String(hour).padStart(2, '0')}:00`,
      solar: snapshot.solarKw,
      load: snapshot.buildingLoadKw,
      neighborhood: snapshot.neighborhoodExportKw,
      battery: snapshot.batterySoc,
    }
  })
}
