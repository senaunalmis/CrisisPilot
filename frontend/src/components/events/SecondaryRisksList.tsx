import type { Event } from '@/entities/types'

interface SecondaryRisksListProps {
  event: Event
}

export const SecondaryRisksList = ({ event }: SecondaryRisksListProps) => {
  if (!event.analysis?.secondary_risks || event.analysis.secondary_risks.length === 0) return null

  return (
    <div>
      <div className="text-[10px] font-label-caps text-on-surface-variant mb-2">SECONDARY RISKS</div>
      <div className="space-y-2">
        {event.analysis.secondary_risks.map((item, index) => {
          const risk = typeof item === 'string' ? item : item.action || JSON.stringify(item)
          // The analysis gives no level for secondary risks, so none is shown.
          return (
            <div key={index} className="bg-surface-container border border-outline-variant p-2 rounded">
              <p className="text-sm text-on-surface leading-tight">{risk}</p>
            </div>
          )
        })}
      </div>
    </div>
  )
}
