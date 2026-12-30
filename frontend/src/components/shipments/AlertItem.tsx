import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useReviewAlert } from '@/hooks/useShipments'
import { getRefusal } from '@/services/shipmentService'
import { Button } from '@/shared/ui'
import type { ShipmentAlert } from '@/entities/types'
import { ReasonForm } from './ReasonForm'

interface AlertItemProps {
  shipmentId: string
  routeVersion: number
  alert: ShipmentAlert
}

export const AlertItem = ({ shipmentId, routeVersion, alert }: AlertItemProps) => {
  const review = useReviewAlert(shipmentId)
  const [isReviewing, setIsReviewing] = useState(false)

  return (
    <li className={`p-2 rounded border text-xs ${alert.review ? 'border-outline-variant' : 'border-[#F85149]'}`}>
      <Link to={`/events?event=${alert.eventId}`} className="font-bold text-on-surface hover:underline">
        {alert.title}
      </Link>
      <p className="text-on-surface-variant mt-0.5">
        {alert.locationName}
        {alert.crisisLevel && ` · ${alert.crisisLevel}`} · {alert.distanceKm} km from the route ·{' '}
        {alert.daysAhead < 0.1 ? 'at the ship now' : `${alert.daysAhead} days ahead`}
      </p>
      {alert.review ? (
        <p className="text-on-surface-variant mt-1">
          Route kept: {alert.review.reason} ({alert.review.decided_by},{' '}
          {new Date(alert.review.decided_at).toLocaleString()})
        </p>
      ) : isReviewing ? (
        <div className="mt-2">
          <ReasonForm
            submitLabel="Keep the route"
            isPending={review.isPending}
            onSubmit={(decision) =>
              review.mutate({ ...decision, event_id: alert.eventId, route_version: routeVersion })
            }
            onCancel={() => setIsReviewing(false)}
          />
        </div>
      ) : (
        <Button variant="outline" size="sm" onClick={() => setIsReviewing(true)} className="mt-2 w-full">
          Reviewed, keep the route
        </Button>
      )}
      {review.isError && (
        <p role="alert" className="mt-1 text-[#d29922]">
          {getRefusal(review.error, 'The review could not be saved.')}
        </p>
      )}
    </li>
  )
}
