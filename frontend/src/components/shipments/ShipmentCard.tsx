import { Badge } from '@/shared/ui'
import type { Shipment } from '@/entities/types'
import { formatDays } from '@/utils/formatDays'

const STATUS_LABELS: Record<Shipment['status'], string> = {
  planned: 'Not departed',
  underway: 'Under way (estimated)',
  arrived: 'Arrived (estimated)',
}

interface ShipmentCardProps {
  shipment: Shipment
  isSelected: boolean
  onSelect: () => void
}

export const ShipmentCard = ({ shipment, isSelected, onSelect }: ShipmentCardProps) => {
  const { daysAfterNeed, daysAfterStock } = shipment.impact
  const problems = [
    daysAfterNeed !== null && daysAfterNeed > 0 && `${formatDays(daysAfterNeed)} too late`,
    daysAfterStock !== null && daysAfterStock > 0 && `no stock for ${formatDays(daysAfterStock)}`,
  ].filter(Boolean)
  const openAlerts = shipment.alerts.filter((alert) => !alert.review).length

  return (
    <button
      onClick={onSelect}
      aria-pressed={isSelected}
      className={`w-full text-left p-density-med rounded bg-surface-container border ${
        isSelected ? 'border-primary' : 'border-outline-variant'
      }`}
    >
      <span className="flex justify-between gap-2 text-sm font-bold text-on-surface">
        {shipment.name}
        {openAlerts > 0 && (
          <Badge variant="critical">
            {openAlerts} {openAlerts === 1 ? 'alert' : 'alerts'}
          </Badge>
        )}
      </span>
      <span className="block text-xs text-on-surface mt-1">
        {shipment.origin.name} → {shipment.destination.name}
      </span>
      <span className="block text-[11px] text-on-surface-variant mt-1">
        {STATUS_LABELS[shipment.status]}
        {shipment.status === 'planned' && ` · leaves ${new Date(shipment.startedAt).toLocaleString()}`}
        {shipment.status !== 'arrived' &&
          ` · ${shipment.remainingNm.toLocaleString()} nm left · arrives about ${new Date(shipment.arrivesAt).toLocaleDateString()}`}
      </span>
      {problems.length > 0 && (
        <span className="block text-[11px] text-[#F85149] font-bold mt-1">On this route: {problems.join(', ')}</span>
      )}
    </button>
  )
}
