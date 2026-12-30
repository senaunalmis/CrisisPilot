import type { Event } from '@/entities/types'
import { formatMetric } from '@/utils/formatMetric'

interface ImpactTimelineProps {
  selectedEvent: Event | null
}

const NEUTRAL_STYLE = 'bg-surface-variant border-outline-variant text-on-surface'

const EVENT_STYLES: Partial<Record<Event['status'], string>> = {
  critical: 'bg-error/10 border-error text-error',
  elevated: 'bg-[#d29922]/10 border-[#d29922] text-[#d29922]',
}

/** The steps that the analysis knows. A figure without evidence is left out. */
const getSteps = ({ zoneName, status, location, analysis }: Event) => {
  const { delay_days: delay, cost_increase_percent: cost } = analysis?.supply_chain_impact ?? {}
  return [
    { label: `Event: ${zoneName}`, style: EVENT_STYLES[status] ?? NEUTRAL_STYLE },
    ...(location ? [{ label: `Region: ${location.name}`, style: NEUTRAL_STYLE }] : []),
    ...(typeof delay === 'number'
      ? [{ label: `Delay: ${formatMetric(delay, { suffix: ' days' })}`, style: NEUTRAL_STYLE }]
      : []),
    ...(typeof cost === 'number'
      ? [{ label: `Cost: ${formatMetric(cost, { prefix: '+', suffix: '%' })}`, style: NEUTRAL_STYLE }]
      : []),
  ]
}

export const ImpactTimeline = ({ selectedEvent }: ImpactTimelineProps) => (
  <div className="flex-1 min-w-0 p-density-med border-r border-outline-variant flex flex-col">
    <h3 className="text-label-caps font-label-caps text-on-surface-variant mb-4">Cascading Impact Preview</h3>
    {selectedEvent ? (
      <ol className="flex-1 flex items-center px-2 gap-4">
        {getSteps(selectedEvent).map(({ label, style }, index) => (
          <li key={label} className="flex-1 min-w-0 flex items-center gap-4">
            {index > 0 && (
              <span aria-hidden className="text-on-surface-variant">
                →
              </span>
            )}
            <span
              title={label}
              className={`flex-1 truncate px-2 py-1 border text-[10px] font-label-caps rounded text-center ${style}`}
            >
              {label}
            </span>
          </li>
        ))}
      </ol>
    ) : (
      <div className="flex-1 flex items-center justify-center">
        <p className="text-on-surface-variant text-sm">Select an event to view cascading impact</p>
      </div>
    )}
  </div>
)
