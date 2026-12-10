import { Link } from 'react-router-dom'
import { Card, Icon } from '@/shared/ui'
import type { Event } from '@/entities/types'
import { formatMetric } from '@/utils/formatMetric'

interface RecentAnalysesProps {
  events: Event[]
}

const LEVEL_BORDER: Record<Event['status'], string> = {
  critical: 'border-[#F85149]',
  elevated: 'border-primary',
  monitoring: 'border-[#d29922]',
  stable: 'border-outline-variant',
}

/** The latest analyzed events, each linked to its analysis. */
export const RecentAnalyses = ({ events }: RecentAnalysesProps) => (
  <Card className="col-span-4 row-span-2 flex flex-col overflow-hidden">
    <div className="px-density-med py-density-high border-b border-outline-variant bg-surface-container-highest/50 flex justify-between items-center">
      <span className="text-label-caps font-label-caps text-on-surface uppercase tracking-widest flex items-center gap-2">
        <Icon name="history" className="text-[16px]" />
        Recent Analyses
      </span>
    </div>
    <div className="flex-1 overflow-y-auto p-density-high flex flex-col gap-1">
      {events.length === 0 && (
        <p className="text-on-surface-variant text-sm p-2">No events analyzed yet.</p>
      )}
      {events.map((event) => (
        <Link
          key={event.id}
          to={`/events?event=${event.id}`}
          className={`block p-2 hover:bg-surface-variant/50 rounded transition-colors border-l-2 ${LEVEL_BORDER[event.status]}`}
        >
          <div className="text-[12px] font-bold text-on-surface">{event.zoneName}</div>
          <div className="text-[10px] text-on-surface-variant mt-0.5 flex justify-between gap-2">
            <span>{event.region}</span>
            <span>{new Date(event.timestamp).toLocaleString([], { dateStyle: 'short', timeStyle: 'short' })}</span>
          </div>
          <div className="text-[10px] text-on-surface-variant mt-0.5">
            Risk {formatMetric(event.riskScore)} · Recommended: {event.primaryThreatVector}
          </div>
        </Link>
      ))}
    </div>
  </Card>
)
