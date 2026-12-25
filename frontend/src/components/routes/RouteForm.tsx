import { useEffect, useMemo, useRef, useState, type FormEvent } from 'react'
import type { RouteOptions, RoutePlanRequest } from '@/entities/types'
import { PortInput, PortList, formatPort } from './PortInput'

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
  /** Plan the remembered supply line at once, e.g. when opened from an event. */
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
  const [closedPassages, setClosedPassages] = useState(prefill?.closedPassages ?? affectedPassages)

  const portCodes = useMemo(
    () => new Map(options.ports.map((port) => [formatPort(port), port.code])),
    [options.ports]
  )
  const originCode = portCodes.get(origin)
  const destinationCode = portCodes.get(destination)
  const speedKnots = Number(speed)
  const isReady =
    originCode !== undefined &&
    destinationCode !== undefined &&
    originCode !== destinationCode &&
    speedKnots > 0 &&
    speedKnots <= MAX_SPEED_KNOTS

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
    })
  }

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault()
    submit()
  }

  const hasPlannedOnOpen = useRef(false)
  useEffect(() => {
    if (planOnOpen && isReady && !hasPlannedOnOpen.current) {
      hasPlannedOnOpen.current = true
      submit()
    }
  })

  return (
    <form onSubmit={handleSubmit} className="p-density-med space-y-3 border-b border-outline-variant">
      <PortList ports={options.ports} />
      <PortInput label="From" value={origin} onChange={setOrigin} />
      <PortInput label="To" value={destination} onChange={setDestination} />

      <fieldset>
        <legend className="text-[11px] text-on-surface-variant mb-1">Closed passages (you decide)</legend>
        <div className="grid grid-cols-2 gap-1">
          {options.passages.map((passage) => (
            <label key={passage.id} className="flex items-center gap-1.5 text-xs text-on-surface">
              <input
                type="checkbox"
                checked={closedPassages.includes(passage.id)}
                onChange={() => togglePassage(passage.id)}
              />
              {passage.name}
            </label>
          ))}
        </div>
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

      <button
        type="submit"
        disabled={!isReady || isPlanning}
        className="w-full bg-primary text-on-primary py-2 rounded font-label-caps font-bold hover:bg-primary/90 disabled:opacity-50"
      >
        {isPlanning ? 'Calculating...' : 'Calculate routes'}
      </button>
      {!isReady && (
        <p className="text-[11px] text-on-surface-variant">Choose two different ports from the suggestions.</p>
      )}
    </form>
  )
}
