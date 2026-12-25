import { useState, type FormEvent } from 'react'
import type { PersonalDecision } from '@/entities/types'
import { readDecidedBy, saveDecidedBy } from '@/utils/decidedBy'

interface ReasonFormProps {
  submitLabel: string
  isPending: boolean
  onSubmit: (decision: PersonalDecision) => void
  onCancel: () => void
}

/** Every decision on a shipment is recorded with a reason and a name. */
export const ReasonForm = ({ submitLabel, isPending, onSubmit, onCancel }: ReasonFormProps) => {
  const [reason, setReason] = useState('')
  const [name, setName] = useState(readDecidedBy)
  const isReady = reason.trim() !== '' && name.trim() !== ''

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault()
    if (!isReady) return
    saveDecidedBy(name.trim())
    onSubmit({ reason: reason.trim(), decided_by: name.trim() })
  }

  const inputClass =
    'w-full bg-surface-container-lowest border border-outline-variant rounded px-2 py-1 text-xs text-on-surface'

  return (
    <form onSubmit={handleSubmit} className="space-y-1.5">
      <textarea
        value={reason}
        onChange={(event) => setReason(event.target.value)}
        aria-label="Reason"
        placeholder="Reason"
        rows={2}
        maxLength={2000}
        className={inputClass}
      />
      <input
        value={name}
        onChange={(event) => setName(event.target.value)}
        aria-label="Your name and role"
        placeholder="Your name and role"
        maxLength={100}
        className={inputClass}
      />
      <div className="flex gap-2">
        <button
          type="submit"
          disabled={!isReady || isPending}
          className="flex-1 bg-primary text-on-primary py-1.5 rounded text-xs font-bold hover:bg-primary/90 disabled:opacity-50"
        >
          {isPending ? 'Saving...' : submitLabel}
        </button>
        <button type="button" onClick={onCancel} className="px-3 text-xs text-on-surface-variant hover:text-on-surface">
          Cancel
        </button>
      </div>
    </form>
  )
}
