import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Card } from '@/shared/ui'
import { LazyEventMap } from '@/components/map/LazyEventMap'
import type { Event } from '@/entities/types'

interface RiskHeatmapProps {
  events: Event[]
}

const PERIODS = [
  { label: 'ALL', hours: Infinity },
  { label: '24H', hours: 24 },
]

export const RiskHeatmap = ({ events }: RiskHeatmapProps) => {
  const navigate = useNavigate()
  const [hours, setHours] = useState(Infinity)

  const visibleEvents = events.filter(
    (event) => Date.now() - new Date(event.timestamp).getTime() <= hours * 60 * 60 * 1000
  )

  return (
    <Card className="col-span-8 row-span-2 flex flex-col overflow-hidden">
      <div className="px-density-med py-density-high border-b border-outline-variant flex justify-between items-center bg-surface-container/50">
        <span className="text-label-caps font-label-caps text-on-surface uppercase tracking-widest">
          Global Risk Map
        </span>
        <div className="flex gap-2">
          {PERIODS.map((period) => (
            <button
              key={period.label}
              onClick={() => setHours(period.hours)}
              aria-pressed={hours === period.hours}
              className={`text-label-caps font-label-caps border border-outline-variant px-2 py-0.5 rounded hover:bg-surface-variant/50 ${
                hours === period.hours ? 'text-primary' : 'text-on-surface-variant'
              }`}
            >
              {period.label}
            </button>
          ))}
        </div>
      </div>
      <div className="flex-1 min-h-0">
        <LazyEventMap events={visibleEvents} onEventSelect={(event) => navigate(`/events?event=${event.id}`)} />
      </div>
    </Card>
  )
}
