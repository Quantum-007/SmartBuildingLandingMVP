import { describe, it, expect } from 'vitest'
import {
  MICROGRID_EVENTS,
  computeMicrogridState,
  neighborhoodDemandKw,
  solarGenerationKw,
} from '../lib/marylandMicrogrid'

describe('maryland microgrid simulation', () => {
  it('produces more solar at midday than at night', () => {
    expect(solarGenerationKw(13)).toBeGreaterThan(solarGenerationKw(2))
    expect(solarGenerationKw(2)).toBe(0)
  })

  it('raises neighborhood demand during a Maryland peak event', () => {
    expect(neighborhoodDemandKw(18, MICROGRID_EVENTS.peak)).toBeGreaterThan(
      neighborhoodDemandKw(18, MICROGRID_EVENTS.normal)
    )
  })

  it('sends more surplus to neighborhood homes when export priority is high', () => {
    const low = computeMicrogridState({ hour: 13, exportPriority: 10, batterySoc: 80, tick: 0 })
    const high = computeMicrogridState({ hour: 13, exportPriority: 95, batterySoc: 80, tick: 0 })

    expect(high.neighborhoodExportKw).toBeGreaterThan(low.neighborhoodExportKw)
    expect(high.homesPowered).toBeGreaterThanOrEqual(low.homesPowered)
  })

  it('islands the campus and drops Pepco import during an outage', () => {
    const normal = computeMicrogridState({ hour: 19, exportPriority: 70, batterySoc: 76, event: MICROGRID_EVENTS.normal })
    const outage = computeMicrogridState({ hour: 19, exportPriority: 70, batterySoc: 76, event: MICROGRID_EVENTS.outage })

    expect(outage.islanded).toBe(true)
    expect(outage.gridImportKw).toBe(0)
    expect(outage.gridExportKw).toBe(0)
    expect(outage.gridStatus).toMatch(/outage/i)
    expect(normal.islanded).toBe(false)
  })

  it('increases estimated savings during peak pricing', () => {
    const normal = computeMicrogridState({ hour: 14, exportPriority: 80, event: MICROGRID_EVENTS.normal })
    const peak = computeMicrogridState({ hour: 14, exportPriority: 80, event: MICROGRID_EVENTS.peak })

    expect(peak.utilityRate).toBeGreaterThan(normal.utilityRate)
    expect(peak.hourlySavingsUsd).toBeGreaterThan(normal.hourlySavingsUsd)
  })
})
