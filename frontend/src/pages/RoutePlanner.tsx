import { useMemo, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { LazyEventMap } from '@/components/map/LazyEventMap'
import { RouteForm } from '@/components/routes/RouteForm'
import { RouteResults, getRouteOptions } from '@/components/routes/RouteResults'
import { TrackShipmentForm } from '@/components/shipments/TrackShipmentForm'
import { useRouteEvent, useRouteOptions, useRoutePlan } from '@/hooks/useRoutePlanning'
import { ErrorState, LoadingState } from '@/shared/ui'
import type { RoutePlanRequest } from '@/entities/types'

export const RoutePlanner = () => {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const eventId = searchParams.get('event')

  const options = useRouteOptions()
  const routeEvent = useRouteEvent(eventId)
  const plan = useRoutePlan(eventId)
  const [selectedIndex, setSelectedIndex] = useState(0)

  const routeOptions = useMemo(() => (plan.data ? getRouteOptions(plan.data) : []), [plan.data])
  const mapRoutes = useMemo(
    () =>
      routeOptions.map(({ route, color, isClosed }, index) => ({
        coordinates: route.coordinates,
        color,
        isDashed: isClosed,
        isSelected: index === selectedIndex,
      })),
    [routeOptions, selectedIndex]
  )

  if (options.isLoading || routeEvent.isLoading) return <LoadingState />
  if (!options.data) return <ErrorState message="Failed to load ports" onRetry={() => options.refetch()} />
  if (routeEvent.error) return <ErrorState message="Failed to load the event" onRetry={() => routeEvent.refetch()} />

  const event = routeEvent.data?.event
  const affectedNames = (routeEvent.data?.affectedPassages ?? []).map(
    (id) => options.data?.passages.find((passage) => passage.id === id)?.name ?? id
  )

  // The assistant links to /routes?from=<port>&to=<port>&closed=<ids>&speed=<knots>
  const from = searchParams.get('from')
  const to = searchParams.get('to')
  const passageIds = options.data.passages.map((passage) => passage.id)
  const prefill =
    from && to
      ? {
          origin: from,
          destination: to,
          closedPassages: (searchParams.get('closed') ?? '').split(',').filter((id) => passageIds.includes(id)),
          speed: searchParams.get('speed') ?? '',
        }
      : undefined

  const handleSubmit = (request: RoutePlanRequest) =>
    plan.mutate(request, {
      // Show the shortest open route first.
      onSuccess: (result) => setSelectedIndex(!result.isUsualOpen && result.alternatives.length > 0 ? 1 : 0),
    })

  return (
    <main className="flex-1 flex overflow-hidden bg-surface-container-lowest">
      <div className="w-96 shrink-0 border-r border-outline-variant bg-surface overflow-y-auto">
        <div className="p-density-med border-b border-outline-variant bg-surface-container">
          <h1 className="text-label-caps font-label-caps text-on-surface">Route Planner</h1>
          {event && (
            <>
              <p className="text-xs text-on-surface-variant mt-1">
                {event.zoneName} ({event.region})
              </p>
              <p className="text-[11px] text-on-surface-variant mt-1">
                {affectedNames.length > 0
                  ? `Within 300 km of the event: ${affectedNames.join(', ')}. Marked as closed; you decide. `
                  : 'No sea passage lies within 300 km of the event, so no passage is marked as closed. '}
                Enter the ports of the supply line to check.
              </p>
            </>
          )}
        </div>
        <RouteForm
          key={searchParams.toString()}
          prefill={prefill}
          options={options.data}
          affectedPassages={routeEvent.data?.affectedPassages ?? []}
          isPlanning={plan.isPending}
          planOnOpen={eventId !== null || prefill !== undefined}
          onSubmit={handleSubmit}
        />
        {plan.error && (
          <p role="alert" className="p-density-med text-sm text-[#d29922]">
            The routes could not be calculated.
          </p>
        )}
        {plan.variables && routeOptions.length > 0 && (
          <RouteResults
            options={routeOptions}
            selectedIndex={selectedIndex}
            isTooLargeForPanama={plan.variables.too_large_for_panama}
            onSelect={setSelectedIndex}
          />
        )}
        {plan.variables && routeOptions[selectedIndex] && !routeOptions[selectedIndex].isClosed && (
          <TrackShipmentForm request={plan.variables} route={routeOptions[selectedIndex].route} />
        )}
      </div>
      <div className="flex-1 min-w-0">
        <LazyEventMap
          events={event ? [event] : []}
          routes={mapRoutes}
          onEventSelect={(selected) => navigate(`/events?event=${selected.id}`)}
        />
      </div>
    </main>
  )
}
