import { useState, type FormEvent } from 'react'
import { useChangeNeeds } from '@/hooks/useShipments'
import type { DeliveryNeeds, Shipment } from '@/entities/types'
import { fromDateInput, toDateInput } from '@/utils/dateInput'
import { NeedFields, isNeedPossible } from './NeedFields'

interface NeedsFormProps {
  shipment: Shipment
  onClose: () => void
}

export const NeedsForm = ({ shipment, onClose }: NeedsFormProps) => {
  const change = useChangeNeeds(shipment.id)
  // The shipment is loaded again every minute, so the dates that the person started from are kept.
  const [initial] = useState(() => ({
    neededBy: toDateInput(shipment.neededBy),
    stockUntil: toDateInput(shipment.stockUntil),
  }))
  const [neededBy, setNeededBy] = useState(initial.neededBy)
  const [stockUntil, setStockUntil] = useState(initial.stockUntil)

  const departureDay = toDateInput(shipment.departedAt)
  const isPossible = isNeedPossible(neededBy, departureDay)

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault()
    if (!isPossible) return
    // Only what the person changed is sent, so that it cannot undo the change of somebody else.
    const needs: Partial<DeliveryNeeds> = {}
    if (neededBy !== initial.neededBy) needs.needed_by = fromDateInput(neededBy)
    if (stockUntil !== initial.stockUntil) needs.stock_until = fromDateInput(stockUntil)
    change.mutate(needs, { onSuccess: onClose })
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-2">
      <NeedFields
        departureDay={departureDay}
        neededBy={neededBy}
        stockUntil={stockUntil}
        onNeededByChange={setNeededBy}
        onStockUntilChange={setStockUntil}
      />
      <div className="flex gap-2">
        <button
          type="submit"
          disabled={!isPossible || change.isPending}
          className="flex-1 border border-primary text-primary py-1 rounded text-xs font-bold disabled:opacity-50"
        >
          {change.isPending ? 'Saving...' : 'Save dates'}
        </button>
        <button type="button" onClick={onClose} className="px-3 text-xs text-on-surface-variant hover:text-on-surface">
          Cancel
        </button>
      </div>
      {change.isError && (
        <p role="alert" className="text-xs text-[#d29922]">
          The dates could not be saved. They must be within two years of today, and the delivery not before the departure.
        </p>
      )}
    </form>
  )
}
