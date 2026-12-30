import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { useSaveScenario } from '@/hooks/useScenarios'
import { Button } from '@/shared/ui'
import { readDecidedBy, saveDecidedBy } from '@/utils/decidedBy'

const INPUT_CLASS =
  'w-full bg-surface-container-lowest border border-outline-variant rounded px-2 py-1 text-sm text-on-surface'

interface SaveScenarioFormProps {
  closedPassages: string[]
  eventId?: string
}

/** Keeps the present closure, so that it can be opened and compared later. */
export const SaveScenarioForm = ({ closedPassages, eventId }: SaveScenarioFormProps) => {
  const save = useSaveScenario()
  const [name, setName] = useState('')
  const [note, setNote] = useState('')
  const [savedBy, setSavedBy] = useState(readDecidedBy)

  const isReady = closedPassages.length > 0 && name.trim() !== '' && savedBy.trim() !== ''

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault()
    if (!isReady || save.isPending) return
    saveDecidedBy(savedBy.trim())
    save.mutate(
      {
        name: name.trim(),
        note: note.trim(),
        closed_passages: closedPassages,
        event_id: eventId,
        saved_by: savedBy.trim(),
      },
      {
        onSuccess: () => {
          setName('')
          setNote('')
        },
      }
    )
  }

  return (
    <form onSubmit={handleSubmit} className="p-density-med space-y-2 border-t border-outline-variant">
      <h2 className="text-label-caps font-label-caps text-on-surface">Save this scenario</h2>
      <input
        value={name}
        onChange={(event) => setName(event.target.value)}
        aria-label="Name of the scenario"
        placeholder="Name of the scenario"
        maxLength={100}
        className={INPUT_CLASS}
      />
      <textarea
        value={note}
        onChange={(event) => setNote(event.target.value)}
        aria-label="Note (optional)"
        placeholder="Note (optional)"
        rows={2}
        maxLength={2000}
        className={INPUT_CLASS}
      />
      <input
        value={savedBy}
        onChange={(event) => setSavedBy(event.target.value)}
        aria-label="Your name and role"
        placeholder="Your name and role"
        maxLength={100}
        className={INPUT_CLASS}
      />
      <Button type="submit" disabled={!isReady || save.isPending} className="w-full disabled:opacity-50">
        {save.isPending ? 'Saving...' : 'Save'}
      </Button>
      {closedPassages.length === 0 && (
        <p className="text-[11px] text-on-surface-variant">Mark a passage as closed first.</p>
      )}
      {save.data && (
        <p role="status" className="text-sm text-on-surface">
          Saved:{' '}
          <Link to={`/scenarios/${save.data.id}`} className="text-primary hover:underline">
            {save.data.name}
          </Link>
        </p>
      )}
      {save.isError && (
        <p role="alert" className="text-sm text-[#d29922]">
          The scenario could not be saved.
        </p>
      )}
    </form>
  )
}
