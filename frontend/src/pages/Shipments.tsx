import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { LazyEventMap } from '@/components/map/LazyEventMap'
import type { RouteOption } from '@/components/routes/RouteResults'
import { ShipmentCard } from '@/components/shipments/ShipmentCard'
import { ShipmentDetails } from '@/components/shipments/ShipmentDetails'
import { useEvents } from '@/hooks/useEvents'
import { useRouteOptions } from '@/hooks/useRoutePlanning'
import { useShipments } from '@/hooks/useShipments'
import { ErrorState, LoadingState } from '@/shared/ui'
import type { Shipment } from '@/entities/types'

const ROUTE_COLOR = '#3fb950'
const ALERT_COLOR = '#F85149'

interface RoutePreview {
  shipmentId: string
  options: RouteOption[]
  selectedIndex: number
}

const hasOpenAlert = (shipment: Shipment) => shipment.alerts.some((alert) => !alert.review)

export const Shipments = () => {
  const navigate = useNavigate()
  const [searchParams, setSearchParams] = useSearchParams()
  const list = useShipments()
  const events = useEvents()
  const routeOptions = useRouteOptions()
  const [preview, setPreview] = useState<RoutePreview | null>(null)

  const shipments = useMemo(() => {
    const all = list.data?.shipments ?? []
    // Shipments that need a decision come first.
    return [...all.filter(hasOpenAlert), ...all.filter((shipment) => !hasOpenAlert(shipment))]
  }, [list.data])
  const selectedId = searchParams.get('shipment')
  const selected = shipments.find((shipment) => shipment.id === selectedId) ?? shipments[0]

  const mapRoutes = useMemo(() => {
    if (!selected) return []
    const options = preview?.shipmentId === selected.id ? preview.options : []
    const isPreviewing = options.length > 0
    return [
      {
        coordinates: selected.coordinates,
        color: hasOpenAlert(selected) ? ALERT_COLOR : ROUTE_COLOR,
        isDashed: isPreviewing,
        isSelected: !isPreviewing,
      },
      ...options.map(({ route, color }, index) => ({
        coordinates: route.coordinates,
        color,
        isSelected: index === preview?.selectedIndex,
      })),
    ]
  }, [selected, preview])

  const alertEventIds = useMemo(
    () => new Set(shipments.flatMap((shipment) => shipment.alerts.map((alert) => alert.eventId))),
    [shipments]
  )
  const alertEvents = useMemo(
    () => (events.data?.events ?? []).filter((event) => alertEventIds.has(event.id)),
    [events.data, alertEventIds]
  )

  // A new alert can be about an event that was analyzed after the events were loaded.
  const isEventMissing = events.data !== undefined && alertEvents.length < alertEventIds.size
  const { refetch: refetchEvents } = events
  useEffect(() => {
    if (isEventMissing) refetchEvents()
  }, [isEventMissing, alertEventIds, refetchEvents])

  if (list.isLoading) return <LoadingState />
  if (!list.data) return <ErrorState message="Failed to load the shipments" onRetry={() => list.refetch()} />

  const select = (id: string) => {
    if (id === selected?.id) return
    setPreview(null)
    setSearchParams({ shipment: id })
  }

  return (
    <main className="flex-1 flex overflow-hidden bg-surface-container-lowest">
      <div className="w-96 shrink-0 border-r border-outline-variant bg-surface overflow-y-auto">
        <div className="p-density-med border-b border-outline-variant bg-surface-container">
          <h1 className="text-label-caps font-label-caps text-on-surface">Shipments</h1>
          <p className="text-[11px] text-on-surface-variant mt-1">
            Positions are estimated from the departure time and the speed. They are not reports from the ships. An alert
            means that an event analyzed in the last {list.data.alertMaxAgeDays} days lies within{' '}
            {list.data.alertDistanceKm} km of the rest of the route.
          </p>
          {list.isError && (
            <p role="alert" className="text-xs text-[#d29922] mt-1">
              The last update failed. Alerts may be missing.
            </p>
          )}
        </div>
        {shipments.length === 0 ? (
          <p className="p-density-med text-sm text-on-surface-variant">
            No shipments yet. Calculate a route in the{' '}
            <Link to="/routes" className="text-primary hover:underline">
              Route Planner
            </Link>{' '}
            and choose Track shipment.
          </p>
        ) : (
          <div className="p-density-med space-y-2">
            {shipments.map((shipment) => (
              <div key={shipment.id} className="space-y-2">
                <ShipmentCard
                  shipment={shipment}
                  isSelected={shipment.id === selected?.id}
                  onSelect={() => select(shipment.id)}
                />
                {shipment.id === selected?.id && (
                  <ShipmentDetails
                    shipment={shipment}
                    passages={routeOptions.data?.passages ?? []}
                    onStartReroute={() => setSearchParams({ shipment: shipment.id }, { replace: true })}
                    onPreview={(options, selectedIndex) =>
                      setPreview({ shipmentId: shipment.id, options, selectedIndex })
                    }
                  />
                )}
              </div>
            ))}
          </div>
        )}
      </div>
      <div className="flex-1 min-w-0">
        <LazyEventMap
          events={alertEvents}
          routes={mapRoutes}
          ships={shipments.map((shipment) => ({
            id: shipment.id,
            name: shipment.name,
            position: shipment.position,
            hasAlert: hasOpenAlert(shipment),
          }))}
          selectedShipId={selected?.id}
          onShipSelect={select}
          onEventSelect={(event) => navigate(`/events?event=${event.id}`)}
        />
      </div>
    </main>
  )
}
