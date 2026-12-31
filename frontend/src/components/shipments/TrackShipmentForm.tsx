import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { useTrackShipment } from '@/hooks/useShipments'
import { getRefusal } from '@/services/shipmentService'
import type { RoutePlanRequest, SeaRoute } from '@/entities/types'
import { fromDateInput, openPicker } from '@/utils/dateInput'
import { NeedFields, isNeedPossible } from './NeedFields'

interface TrackShipmentFormProps {
  /** The request that the routes were calculated for */
  request: RoutePlanRequest
  route: SeaRoute
}

/** The value of a datetime-local field, which has no time zone of its own. */
const toLocalInput = (date: Date) =>
  new Date(date.getTime() - date.getTimezoneOffset() * 60_000).toISOString().slice(0, 16)

export const TrackShipmentForm = ({ request, route }: TrackShipmentFormProps) => {
  const track = useTrackShipment()
  const [name, setName] = useState('')
  const [departure, setDeparture] = useState(() => toLocalInput(new Date()))
  const [neededBy, setNeededBy] = useState('')
  const [stockUntil, setStockUntil] = useState('')
  const departureDay = departure.slice(0, 10)
  const isReady = name.trim() !== '' && departure !== '' && isNeedPossible(neededBy, departureDay)

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault()
    if (!isReady) return
    track.mutate(
      {
        ...request,
        name: name.trim(),
        departed_at: new Date(departure).toISOString(),
        passages: route.passages,
        needed_by: fromDateInput(neededBy),
        stock_until: fromDateInput(stockUntil),
      },
      {
        onSuccess: () => {
          setName('')
          setNeededBy('')
          setStockUntil('')
        },
      }
    )
  }

  const inputClass =
    'mt-1 w-full bg-surface-container-lowest border border-outline-variant rounded px-2 py-1.5 text-sm text-on-surface'

  return (
    <form onSubmit={handleSubmit} className="p-density-med space-y-2 border-t border-outline-variant">
      <h2 className="text-label-caps font-label-caps text-on-surface">Track a shipment on the selected route</h2>
      <label className="block text-[11px] text-on-surface-variant">
        Shipment name (no confidential details)
        <input value={name} onChange={(event) => setName(event.target.value)} maxLength={100} className={inputClass} />
      </label>
      <label className="block text-[11px] text-on-surface-variant">
        Departure (your local time)
        <input
          type="datetime-local"
          value={departure}
          onClick={openPicker}
          onChange={(event) => setDeparture(event.target.value)}
          className={inputClass}
        />
      </label>
      <NeedFields
        departureDay={departureDay}
        neededBy={neededBy}
        stockUntil={stockUntil}
        onNeededByChange={setNeededBy}
        onStockUntilChange={setStockUntil}
      />
      <button
        type="submit"
        disabled={!isReady || track.isPending}
        className="w-full bg-primary text-on-primary py-2 rounded font-label-caps font-bold hover:bg-primary/90 disabled:opacity-50"
      >
        {track.isPending ? 'Saving...' : 'Track shipment'}
      </button>
      {track.isSuccess && (
        <p role="status" className="text-sm text-on-surface">
          {track.data.name} is tracked.{' '}
          <Link to={`/shipments?shipment=${track.data.id}`} className="text-primary hover:underline">
            Open shipments
          </Link>
        </p>
      )}
      {track.isError && (
        <p role="alert" className="text-sm text-[#d29922]">
          {getRefusal(track.error, 'The shipment could not be saved.')}
        </p>
      )}
    </form>
  )
}
