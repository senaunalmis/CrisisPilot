import { useEffect, useRef, useState } from 'react'
import { RouteResults, type RouteOption } from '@/components/routes/RouteResults'
import { TrafficTable } from '@/components/routes/TrafficTable'
import { useReroute, useRerouteOptions } from '@/hooks/useShipments'
import { getRefusal } from '@/services/getRefusal'
import { Button } from '@/shared/ui'
import type { Passage, PersonalDecision, SeaRoute, Shipment } from '@/entities/types'
import { ImpactLines } from './ImpactLines'
import { ReasonForm } from './ReasonForm'

const OPTION_COLORS = ['#58a6ff', '#bc8cff', '#39c5cf']

interface ReroutePanelProps {
  shipment: Shipment
  passages: Passage[]
  /** Shows the calculated routes on the map */
  onPreview: (options: RouteOption[], selectedIndex: number) => void
  onClose: () => void
}

const toOptions = (routes: SeaRoute[]): RouteOption[] =>
  routes.map((route, index) => ({
    label: `Option ${index + 1}${index === 0 ? ' (shortest)' : ''}`,
    route,
    color: OPTION_COLORS[index % OPTION_COLORS.length],
    isClosed: false,
  }))

/** The person marks what is closed, compares the routes from the ship onwards, and chooses one. */
export const ReroutePanel = ({ shipment, passages, onPreview, onClose }: ReroutePanelProps) => {
  const [closedPassages, setClosedPassages] = useState(() => [
    ...new Set(shipment.alerts.filter((alert) => !alert.review).flatMap((alert) => alert.affectedPassages)),
  ])
  const [options, setOptions] = useState<RouteOption[] | null>(null)
  const [selectedIndex, setSelectedIndex] = useState(0)
  const plan = useRerouteOptions(shipment.id)
  const reroute = useReroute(shipment.id)

  const show = (next: RouteOption[] | null, index: number) => {
    setOptions(next)
    setSelectedIndex(index)
    onPreview(next ?? [], index)
  }

  const togglePassage = (id: string) => {
    setClosedPassages((current) =>
      current.includes(id) ? current.filter((passage) => passage !== id) : [...current, id]
    )
    // The options belong to the passages they were calculated with.
    show(null, 0)
  }

  const calculate = () => {
    const selected = options?.[selectedIndex]?.route.passages.join()
    plan.mutate(closedPassages, {
      onSuccess: (result) => {
        const index = result.options.findIndex((route) => route.passages.join() === selected)
        show(toOptions(result.options), Math.max(index, 0))
      },
      onError: () => show(null, 0),
    })
  }

  // The effect of each option depends on the dates of the destination. When they
  // change, also through somebody else, the options are calculated again.
  const dates = `${shipment.neededBy} ${shipment.stockUntil}`
  const calculatedDates = useRef(dates)
  useEffect(() => {
    if (calculatedDates.current === dates) return
    calculatedDates.current = dates
    if (options || plan.isPending) calculate()
  })

  const handleReroute = (decision: PersonalDecision) => {
    if (!options || !plan.data) return
    reroute.mutate(
      {
        ...decision,
        closed_passages: closedPassages,
        passages: options[selectedIndex].route.passages,
        route_version: plan.data.routeVersion,
      },
      { onSuccess: onClose }
    )
  }

  const error = plan.error ?? reroute.error

  return (
    <div className="space-y-2 border-t border-outline-variant pt-2">
      {/* A change during the calculation would not match the routes that it returns. */}
      <fieldset disabled={plan.isPending}>
        <legend className="text-[11px] text-on-surface-variant mb-1">
          Closed passages (those near an alert are marked; you decide)
        </legend>
        <TrafficTable passages={passages} closedPassages={closedPassages} onToggle={togglePassage} />
      </fieldset>
      <button
        onClick={calculate}
        disabled={plan.isPending}
        className="w-full border border-primary text-primary py-1.5 rounded text-xs font-bold disabled:opacity-50"
      >
        {plan.isPending ? 'Calculating...' : 'Calculate routes from the estimated position'}
      </button>
      {options && plan.data?.insideClosedPassage && (
        <p role="alert" className="text-xs text-[#d29922]">
          The estimated position is inside a passage that you marked as closed: {plan.data.insideClosedPassage}. The
          first part of these routes still goes through it. Check with the ship.
        </p>
      )}
      {options?.length === 0 && (
        <p role="alert" className="text-xs text-[#d29922]">
          No sea route is left with these passages closed. Wait, or plan another port, land or air transport.
        </p>
      )}
      {options && options.length > 0 && (
        <>
          <RouteResults
            options={options}
            selectedIndex={selectedIndex}
            isTooLargeForPanama={shipment.tooLargeForPanama}
            onSelect={(index) => show(options, index)}
          />
          {plan.data && (
            <div>
              <p className="text-[11px] text-on-surface-variant">
                Effect of {options[selectedIndex].label.toLowerCase()} on the destination
              </p>
              <ImpactLines impact={plan.data.options[selectedIndex].impact} />
            </div>
          )}
          <ReasonForm
            submitLabel="Change to the selected route"
            isPending={reroute.isPending || plan.isPending}
            onSubmit={handleReroute}
            onCancel={onClose}
          />
        </>
      )}
      {error && (
        <p role="alert" className="text-xs text-[#d29922]">
          {getRefusal(error, 'The routes could not be calculated or saved.')}
        </p>
      )}
      {!options?.length && (
        <Button variant="outline" size="sm" onClick={onClose} className="w-full">
          Cancel
        </Button>
      )}
    </div>
  )
}
