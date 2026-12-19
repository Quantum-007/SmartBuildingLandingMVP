import { useEffect, useMemo, useState } from 'react'
import {
  MICROGRID_EVENTS,
  buildHistory,
  computeMicrogridState,
} from '../lib/marylandMicrogrid'

export function useMarylandMicrogrid(initialHour = 14) {
  const [hour, setHour] = useState(initialHour)
  const [tick, setTick] = useState(0)
  const [exportPriority, setExportPriority] = useState(62)
  const [event, setEvent] = useState(MICROGRID_EVENTS.normal)
  const [batterySoc, setBatterySoc] = useState(81)
  const [live, setLive] = useState(true)

  const state = useMemo(
    () => computeMicrogridState({ hour, exportPriority, event, batterySoc, tick }),
    [hour, exportPriority, event, batterySoc, tick]
  )

  useEffect(() => {
    if (!live) return undefined
    const interval = setInterval(() => {
      setTick((value) => value + 1)
    }, 4000)
    return () => clearInterval(interval)
  }, [live])

  useEffect(() => {
    if (tick === 0) return
    setBatterySoc((value) => computeMicrogridState({
      hour,
      exportPriority,
      event,
      batterySoc: value,
      tick,
    }).batterySoc)
  }, [tick, hour, exportPriority, event])

  const history = useMemo(() => buildHistory({ ...state, batterySoc }), [state, batterySoc])

  return {
    state,
    history,
    live,
    setLive,
    hour,
    setHour,
    exportPriority,
    setExportPriority,
    event,
    simulatePeak: () => setEvent(MICROGRID_EVENTS.peak),
    simulateOutage: () => setEvent(MICROGRID_EVENTS.outage),
    restoreGrid: () => setEvent(MICROGRID_EVENTS.normal),
  }
}
