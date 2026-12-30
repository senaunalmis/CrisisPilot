import { useState } from 'react'
import { Button, Icon } from '@/shared/ui'
import type { Passage, Shipment } from '@/entities/types'
import { ImpactLines } from './ImpactLines'
import { NeedsForm } from './NeedsForm'

interface ImpactSectionProps {
  shipment: Shipment
  passages: Passage[]
}

/** The effect on the destination: on the current route, and if the passages near the alerts were closed. */
export const ImpactSection = ({ shipment, passages }: ImpactSectionProps) => {
  const [isEditing, setIsEditing] = useState(false)
  const { impact, closure } = shipment
  const hasNeeds = shipment.neededBy !== null || shipment.stockUntil !== null
  const closedNames = closure?.closedPassages
    .map((id) => passages.find((passage) => passage.id === id)?.name ?? id)
    .join(', ')

  return (
    <div className="space-y-2">
      <h3 className="text-[10px] font-label-caps text-on-surface-variant">EFFECT ON THE DESTINATION</h3>
      <div>
        <p className="text-[11px] text-on-surface-variant">Current route</p>
        <ImpactLines impact={impact} />
      </div>
      {closure && (
        <div>
          <p className="text-[11px] text-on-surface-variant">If closed: {closedNames} (shortest way around)</p>
          {closure.impact ? (
            <ImpactLines impact={closure.impact} />
          ) : (
            <p className="text-xs text-[#F85149] font-bold">No sea route is left.</p>
          )}
        </div>
      )}
      {isEditing ? (
        <NeedsForm shipment={shipment} onClose={() => setIsEditing(false)} />
      ) : (
        <Button variant="outline" size="sm" onClick={() => setIsEditing(true)} className="w-full">
          <Icon name="edit_calendar" className="text-base leading-none" />
          {hasNeeds ? 'Change the required date or stock' : 'Add the required date or stock'}
        </Button>
      )}
      <p className="text-[10px] text-on-surface-variant">
        Estimated from the sailing time only. Port time and transport inland come on top.
      </p>
    </div>
  )
}
