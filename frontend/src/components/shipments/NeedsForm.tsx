import { useState, type FormEvent } from 'react'
import { useChangeNeeds } from '@/hooks/useShipments'
import type { Shipment } from '@/entities/types'
import { fromDateInput, toDateInput } from '@/utils/dateInput'
import { NeedFields } from './NeedFields'

interface NeedsFormProps {
  shipment: Shipment
  onClose: () => void
}

export const NeedsForm = ({ shipment, onClose }: NeedsFormProps) => {
  const change = useChangeNeeds(shipment.id)
  const [neededBy, setNeededBy] = useState(() => toDateInput(shipment.neededBy))
  const [stockUntil, setStockUntil] = useState(() => toDateInput(shipment.stockUntil))

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault()
    change.mutate(
      { needed_by: fromDateInput(neededBy), stock_until: fromDateInput(stockUntil) },
      { onSuccess: onClose }
    )
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-2">
      <NeedFields
        neededBy={neededBy}
        stockUntil={stockUntil}
        onNeededByChange={setNeededBy}
        onStockUntilChange={setStockUntil}
      />
      <div className="flex gap-2">
        <button
          type="submit"
          disabled={change.isPending}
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
          The dates could not be saved. They must be within two years of today.
        </p>
      )}
    </form>
  )
}
