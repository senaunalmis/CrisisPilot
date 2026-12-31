import type { Event } from '@/entities/types'
import { getExpectedOutcome } from '@/utils/expectedOutcome'

interface ExpectedOutcomeMetricsProps {
  event: Event
}

export const ExpectedOutcomeMetrics = ({ event }: ExpectedOutcomeMetricsProps) => {
  const figures = getExpectedOutcome(event)
  if (figures.length === 0) return null

  return (
    <div>
      <div className="text-[10px] font-label-caps text-on-surface-variant mb-2">EXPECTED OUTCOME</div>
      <div className="flex gap-2">
        {figures.map(({ label, value, color }) => (
          <div key={label} className="flex-1 bg-surface-container border border-outline-variant p-2 rounded text-center">
            <div className="text-[10px] font-label-caps text-on-surface-variant mb-1 uppercase">{label}</div>
            <div className={`text-data-metric font-bold ${color}`}>{value}</div>
          </div>
        ))}
      </div>
    </div>
  )
}
