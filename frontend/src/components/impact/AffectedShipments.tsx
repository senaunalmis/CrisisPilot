import { Link } from 'react-router-dom'
import type { NetworkImpact } from '@/entities/types'
import { ImpactCard } from './ImpactCard'

export const AffectedShipments = ({ impact }: { impact: NetworkImpact }) => (
  <ImpactCard
    title="Your shipments"
    note="Tracked shipments with a closed passage on the rest of their planned route. Positions are estimated."
  >
    {impact.shipments.length === 0 ? (
      <p className="text-sm text-on-surface">
        {impact.shipmentCount === 0 ? 'No shipments are tracked.' : 'None of your tracked shipments is affected.'}
      </p>
    ) : (
      <ul className="space-y-2 text-sm text-on-surface">
        {impact.shipments.map((shipment) => (
          <li key={shipment.id}>
            <Link to={`/shipments?shipment=${shipment.id}`} className="text-primary hover:underline">
              {shipment.name}
            </Link>{' '}
            {shipment.origin} → {shipment.destination}, through {shipment.closedPassagesAhead.join(', ')}
          </li>
        ))}
      </ul>
    )}
  </ImpactCard>
)
