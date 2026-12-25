import { useState } from 'react'
import type { RouteOption } from '@/components/routes/RouteResults'
import { TrafficTable } from '@/components/routes/TrafficTable'
import { useCloseShipment } from '@/hooks/useShipments'
import type { Passage, Shipment } from '@/entities/types'
import { AlertItem } from './AlertItem'
import { ImpactSection } from './ImpactSection'
import { ReroutePanel } from './ReroutePanel'

interface ShipmentDetailsProps {
  shipment: Shipment
  passages: Passage[]
  /** Keeps this shipment selected, also when a new alert changes the order of the list */
  onStartReroute: () => void
  onPreview: (options: RouteOption[], selectedIndex: number) => void
}

export const ShipmentDetails = ({ shipment, passages, onStartReroute, onPreview }: ShipmentDetailsProps) => {
  const [isRerouting, setIsRerouting] = useState(false)
  const [isClosing, setIsClosing] = useState(false)
  const close = useCloseShipment()
  const passagesAhead = passages.filter((passage) => shipment.passagesAhead.includes(passage.id))

  const startRerouting = () => {
    setIsRerouting(true)
    onStartReroute()
  }

  const stopRerouting = () => {
    setIsRerouting(false)
    onPreview([], 0)
  }

  return (
    <div className="p-density-med space-y-3 rounded border border-outline-variant">
      <p className="text-[11px] text-on-surface-variant">
        {shipment.speedKnots} knots
        {shipment.passages.length > 0 && ` · via ${shipment.passages.join(', ')}`}
      </p>

      {shipment.alerts.length > 0 ? (
        <ul className="space-y-2">
          {shipment.alerts.map((alert) => (
            <AlertItem
              key={alert.eventId}
              shipmentId={shipment.id}
              routeVersion={shipment.routeVersion}
              alert={alert}
            />
          ))}
        </ul>
      ) : (
        <p className="text-xs text-on-surface-variant">No analyzed event near the rest of the route.</p>
      )}

      <ImpactSection shipment={shipment} passages={passages} />

      {/* The panel for a new route shows the traffic of all passages. */}
      {!isRerouting && passagesAhead.length > 0 && (
        <div>
          <h3 className="text-[10px] font-label-caps text-on-surface-variant">SHIP TRAFFIC AHEAD</h3>
          <TrafficTable passages={passagesAhead} />
        </div>
      )}

      {isRerouting ? (
        <ReroutePanel shipment={shipment} passages={passages} onPreview={onPreview} onClose={stopRerouting} />
      ) : (
        shipment.status !== 'arrived' && (
          <button
            onClick={startRerouting}
            className="w-full bg-primary text-on-primary py-1.5 rounded text-xs font-bold hover:bg-primary/90"
          >
            Change the route
          </button>
        )
      )}

      {shipment.routeChanges.length > 0 && (
        <div>
          <h3 className="text-[10px] font-label-caps text-on-surface-variant">ROUTE CHANGES</h3>
          <ul className="space-y-1">
            {shipment.routeChanges.map((change) => (
              <li key={change.decided_at} className="text-xs text-on-surface">
                {change.reason}{' '}
                <span className="text-on-surface-variant">
                  ({change.decided_by}, {new Date(change.decided_at).toLocaleString()})
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {isClosing ? (
        <p className="text-xs text-on-surface">
          Stop tracking? The record is kept, but it leaves this list.{' '}
          <button
            onClick={() => close.mutate(shipment.id)}
            disabled={close.isPending}
            className="text-[#F85149] hover:underline"
          >
            Stop tracking
          </button>{' '}
          <button onClick={() => setIsClosing(false)} className="text-on-surface-variant hover:underline">
            Cancel
          </button>
        </p>
      ) : (
        <button onClick={() => setIsClosing(true)} className="text-xs text-on-surface-variant hover:text-on-surface">
          Stop tracking
        </button>
      )}
      {close.isError && (
        <p role="alert" className="text-xs text-[#d29922]">
          The shipment could not be closed.
        </p>
      )}
    </div>
  )
}
