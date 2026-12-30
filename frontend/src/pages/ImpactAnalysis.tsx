import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { ImpactResults } from '@/components/impact/ImpactResults'
import { SavedScenarios } from '@/components/impact/SavedScenarios'
import { SaveScenarioForm } from '@/components/impact/SaveScenarioForm'
import { TrafficTable } from '@/components/routes/TrafficTable'
import type { Event, Passage } from '@/entities/types'
import { useImpact } from '@/hooks/useImpact'
import { useRouteEvent, useRouteOptions } from '@/hooks/useRoutePlanning'
import { useSettledValue } from '@/hooks/useSettledValue'
import { ErrorState, LoadingState } from '@/shared/ui'

/** What happens to the container network and to the tracked shipments when passages close. */
export const ImpactAnalysis = () => {
  const [searchParams] = useSearchParams()
  const eventId = searchParams.get('event')
  // Given when a saved scenario is calculated again
  const givenIds = searchParams.getAll('closed')
  const options = useRouteOptions()
  const routeEvent = useRouteEvent(eventId)

  if (options.isLoading || routeEvent.isLoading) return <LoadingState />
  if (!options.data) return <ErrorState message="Failed to load the passages" onRetry={() => options.refetch()} />

  const givenPassages = options.data.passages.map(({ id }) => id).filter((id) => givenIds.includes(id))
  // A saved scenario can be calculated without its event, which may have been deleted.
  if (routeEvent.error && givenPassages.length === 0) {
    return <ErrorState message="Failed to load the event" onRetry={() => routeEvent.refetch()} />
  }

  return (
    <ImpactView
      key={searchParams.toString()}
      passages={options.data.passages}
      event={routeEvent.data?.event}
      affectedPassages={routeEvent.data?.affectedPassages ?? []}
      givenPassages={givenPassages}
      isEventMissing={routeEvent.isError}
    />
  )
}

const describeStart = (affectedPassages: string[]) =>
  affectedPassages.length > 0
    ? 'The passages within 300 km of the event start as closed; you decide.'
    : 'No sea passage lies within 300 km of the event, so none is marked as closed.'

interface ImpactViewProps {
  passages: Passage[]
  event?: Event
  /** Passages near the event. They start as closed, and the user can change them. */
  affectedPassages: string[]
  /** Passages of a saved scenario. If there are any, they start as closed instead. */
  givenPassages: string[]
  isEventMissing: boolean
}

const ImpactView = ({ passages, event, affectedPassages, givenPassages, isEventMissing }: ImpactViewProps) => {
  const isGiven = givenPassages.length > 0
  const [closedPassages, setClosedPassages] = useState(isGiven ? givenPassages : affectedPassages)
  const settledPassages = useSettledValue(closedPassages)
  const impact = useImpact(settledPassages)
  const isSettled = settledPassages === closedPassages

  const togglePassage = (id: string) =>
    setClosedPassages((current) =>
      current.includes(id) ? current.filter((passage) => passage !== id) : [...current, id]
    )

  return (
    <main className="flex-1 flex overflow-hidden bg-surface-container-lowest">
      <div className="w-96 shrink-0 border-r border-outline-variant bg-surface overflow-y-auto">
        <div className="p-density-med border-b border-outline-variant bg-surface-container">
          <h1 className="text-label-caps font-label-caps text-on-surface">Impact Analysis</h1>
          <p className="text-[11px] text-on-surface-variant mt-1">
            What happens to container routes and to your shipments if a passage closes?
          </p>
          {event && (
            <p className="text-xs text-on-surface mt-2">
              {event.zoneName} ({event.region}).{' '}
              {isGiven ? 'The passages of the saved scenario start as closed; you decide.' : describeStart(affectedPassages)}
            </p>
          )}
          {isEventMissing && (
            <p role="note" className="text-xs text-[#d29922] mt-2">
              The event of this scenario could not be loaded. The impact is calculated without it.
            </p>
          )}
        </div>
        <fieldset className="p-density-med">
          <legend className="sr-only">Closed passages</legend>
          <TrafficTable passages={passages} closedPassages={closedPassages} onToggle={togglePassage} />
        </fieldset>
        <SaveScenarioForm closedPassages={closedPassages} eventId={event?.id} />
      </div>
      <div className="flex-1 min-w-0 overflow-y-auto p-gutter space-y-gutter">
        <div aria-live="polite">
          {closedPassages.length === 0 ? (
            <p className="text-sm text-on-surface-variant">Mark at least one passage as closed.</p>
          ) : isSettled && impact.data ? (
            <ImpactResults impact={impact.data} />
          ) : isSettled && impact.error ? (
            <ErrorState message="The impact could not be calculated" onRetry={() => impact.refetch()} />
          ) : (
            <LoadingState />
          )}
        </div>
        <SavedScenarios />
      </div>
    </main>
  )
}
