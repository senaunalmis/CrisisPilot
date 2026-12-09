import type { Event } from '@/entities/types'
import { formatMetric } from '@/utils/formatMetric'

export const getStatusLabel = (status: Event['status']) => {
  switch (status) {
    case 'critical': return 'CRITICAL'
    case 'elevated': return 'ELEVATED'
    case 'monitoring': return 'MONITOR'
    default: return 'STABLE'
  }
}

const riskColor = (riskScore: number) =>
  riskScore >= 90 ? 'text-error' : riskScore >= 70 ? 'text-[#d29922]' : 'text-on-surface'

interface EventMetricsProps {
  event: Event
}

/** Risk score, status and location of an event. */
export const EventMetrics = ({ event }: EventMetricsProps) => (
  <div className="grid grid-cols-2 gap-2">
    <div className="bg-surface-container border border-outline-variant p-2 rounded">
      <div className="text-[10px] font-label-caps text-on-surface-variant mb-1">RISK SCORE</div>
      <div className={`text-data-metric text-right ${riskColor(event.riskScore ?? 0)}`}>
        {formatMetric(event.riskScore, { digits: 1 })}
      </div>
    </div>
    <div className="bg-surface-container border border-outline-variant p-2 rounded">
      <div className="text-[10px] font-label-caps text-on-surface-variant mb-1">STATUS</div>
      <div className="text-data-metric text-right text-on-surface">{getStatusLabel(event.status)}</div>
    </div>
    <div className="bg-surface-container border border-outline-variant p-2 rounded col-span-2">
      <div className="text-[10px] font-label-caps text-on-surface-variant mb-1">LOCATION</div>
      <div className="text-data-metric text-on-surface">{event.region}</div>
    </div>
  </div>
)
