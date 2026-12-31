import { useEffect, useMemo, useRef, useState, type FormEvent } from 'react'
import type { RouteOptions, RoutePlanRequest } from '@/entities/types'
import { findPort, formatPort } from '@/utils/findPort'
import { PortInput, PortList } from './PortInput'
import { TrafficTable } from './TrafficTable'

const DEFAULT_SPEED_KNOTS = '14'
const MAX_SPEED_KNOTS = 50
// The last supply line, so that it can be checked again for a new event.
const LAST_LINE_KEY = 'crisispilot.lastSupplyLine'

const readLastLine = () => {
  try {
    const saved = JSON.parse(localStorage.getItem(LAST_LINE_KEY) ?? '{}')
    return {
      origin: typeof saved.origin === 'string' ? saved.origin : '',
      destination: typeof saved.destination === 'string' ? saved.destination : '',
    }
  } catch {
    return { origin: '', destination: '' }
  }
}

/** A supply line to start with, e.g. from the assistant. */
export interface RoutePrefill {
  origin: string
  destination: string
  closedPassages: string[]
  speed: string
}

interface RouteFormProps {
  options: RouteOptions
  /** Passages near the event. They start as closed, and the user can change them. */
  affectedPassages: string[]
  /** Port codes and values that replace the remembered supply line */
  prefill?: RoutePrefill
  isPlanning: boolean
  /** Plan the supply line that the form starts with at once, e.g. when opened from an event. */
  planOnOpen: boolean
  onSubmit: (request: RoutePlanRequest) => void
}

const findPortText = (options: RouteOptions, code: string) => {
  const port = options.ports.find((item) => item.code === code)
  return port ? formatPort(port) : ''
}

export const RouteForm = ({ options, affectedPassages, prefill, isPlanning, planOnOpen, onSubmit }: RouteFormProps) => {
  const [origin, setOrigin] = useState(() =>
    prefill ? findPortText(options, prefill.origin) : readLastLine().origin
  )
  const [destination, setDestination] = useState(() =>
    prefill ? findPortText(options, prefill.destination) : readLastLine().destination
  )
  const [speed, setSpeed] = useState(prefill?.speed || DEFAULT_SPEED_KNOTS)
  const [isTooLargeForPanama, setIsTooLargeForPanama] = useState(false)
  const [closedPassages, setClosedPassages] = useState(prefill?.closedPassages ?? affectedPassages)

  const originCode = useMemo(() => findPort(options.ports, origin)?.code, [options.ports, origin])
  const destinationCode = useMemo(() => findPort(options.ports, destination)?.code, [options.ports, destination])
  const speedKnots = Number(speed)
  const isReady =
    originCode !== undefined &&
    destinationCode !== undefined &&
    originCode !== destinationCode &&
    speedKnots > 0 &&
    speedKnots <= MAX_SPEED_KNOTS

  const getMissing = () => {
    if (!originCode) return 'From: choose a port from the suggestions, or type its name or code.'
    if (!destinationCode) return 'To: choose a port from the suggestions, or type its name or code.'
    if (originCode === destinationCode) return 'Choose two different ports.'
    return `Enter a speed of up to ${MAX_SPEED_KNOTS} knots.`
  }

  const togglePassage = (id: string) =>
    setClosedPassages((current) =>
      current.includes(id) ? current.filter((passage) => passage !== id) : [...current, id]
    )

  const submit = () => {
    if (!isReady) return
    localStorage.setItem(LAST_LINE_KEY, JSON.stringify({ origin, destination }))
    onSubmit({
      origin: originCode,
      destination: destinationCode,
      closed_passages: closedPassages,
      speed_knots: speedKnots,
      too_large_for_panama: isTooLargeForPanama,
    })
  }

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault()
    submit()
  }

  const shouldPlanNow = useRef(planOnOpen && isReady)
  useEffect(() => {
    if (!shouldPlanNow.current) return
    // Not at once: in development React mounts the page twice, and a request
    // of the first time would leave the button on "Calculating..." for ever.
    const start = setTimeout(() => {
      shouldPlanNow.current = false
      submit()
    })
    return () => clearTimeout(start)
  })

  return (
    <form onSubmit={handleSubmit} className="p-density-med space-y-3 border-b border-outline-variant">
      <PortList ports={options.ports} />
      <PortInput label="From" value={origin} onChange={setOrigin} />
      <PortInput label="To" value={destination} onChange={setDestination} />

      <fieldset>
        <legend className="text-[11px] text-on-surface-variant mb-1">Closed passages (you decide)</legend>
        <TrafficTable passages={options.passages} closedPassages={closedPassages} onToggle={togglePassage} />
      </fieldset>

      <label className="flex items-center justify-between text-[11px] text-on-surface-variant">
        Ship speed (knots)
        <input
          type="number"
          min="1"
          max={MAX_SPEED_KNOTS}
          step="0.5"
          value={speed}
          onChange={(event) => setSpeed(event.target.value)}
          className="w-20 bg-surface-container-lowest border border-outline-variant rounded px-2 py-1 text-sm text-on-surface"
        />
      </label>

      <label className="flex items-start gap-2 text-[11px] text-on-surface-variant">
        <input
          type="checkbox"
          checked={isTooLargeForPanama}
          onChange={(event) => setIsTooLargeForPanama(event.target.checked)}
          className="mt-0.5"
        />
        <span>
          <span className="block text-on-surface">The ship is too large for the Panama Canal</span>
          Longer than 370.33 m or wider than 51.25 m. The draft limit changes with the water level; ask the canal.
        </span>
      </label>

      <button
        type="submit"
        disabled={!isReady || isPlanning}
        className="w-full bg-primary text-on-primary py-2 rounded font-label-caps font-bold hover:bg-primary/90 disabled:opacity-50"
      >
        {isPlanning ? 'Calculating...' : 'Calculate routes'}
      </button>
      {!isReady && <p className="text-[11px] text-on-surface-variant">{getMissing()}</p>}
    </form>
  )
}
