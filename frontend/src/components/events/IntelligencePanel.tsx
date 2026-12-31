import { Link } from 'react-router-dom'
import { Icon } from '@/shared/ui'
import { ExpectedOutcomeMetrics } from './ExpectedOutcomeMetrics'
import { TopActionsList } from './TopActionsList'
import { SecondaryRisksList } from './SecondaryRisksList'
import { ResponseOptions } from './ResponseOptions'
import { ConfidenceScore } from './ConfidenceScore'
import { EventMetrics } from './EventMetrics'
import { getStatusLabel } from '@/utils/eventLabels'
import { CurrentDecision } from '@/components/decisions/CurrentDecision'
import { useEventDecisions } from '@/hooks/useDecisions'
import type { Event } from '@/entities/types'

interface IntelligencePanelProps {
  selectedEvent: Event | null
  onEventClose: () => void
  onDecide: () => void
  onShare: () => void
}

export const IntelligencePanel = ({ selectedEvent, onEventClose, onDecide, onShare }: IntelligencePanelProps) => {
  const decisions = useEventDecisions(selectedEvent?.id)
  const currentDecision = decisions.data?.[0]

  if (!selectedEvent) {
    return (
      <div className="w-96 border-l border-outline-variant bg-surface flex flex-col flex-shrink-0 z-10 shadow-[-10px_0_20px_rgba(0,0,0,0.5)]">
        <div className="flex-1 flex items-center justify-center p-density-med">
          <div className="text-center">
            <Icon name="sensors" className="text-on-surface-variant text-4xl mb-4 opacity-50" />
            <p className="text-on-surface-variant text-sm">Select an event to view details</p>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="w-96 border-l border-outline-variant bg-surface flex flex-col flex-shrink-0 z-10 shadow-[-10px_0_20px_rgba(0,0,0,0.5)]">
      <div className="p-density-med border-b border-outline-variant bg-surface-container flex justify-between items-start">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <Icon name="warning" className={`text-[16px] ${selectedEvent.status === 'critical' ? 'text-error' : 'text-[#d29922]'}`} />
            <span className={`text-[10px] font-label-caps ${selectedEvent.status === 'critical' ? 'text-error' : 'text-[#d29922]'}`}>
              {getStatusLabel(selectedEvent.status)} SEVERITY
            </span>
          </div>
          <h2 className="text-headline-md font-headline-md font-bold text-on-surface leading-tight">{selectedEvent.zoneName}</h2>
          {selectedEvent.sourceUrl && (
            <a href={selectedEvent.sourceUrl} target="_blank" rel="noreferrer" className="text-xs text-primary hover:underline">
              Source: {selectedEvent.source}
            </a>
          )}
        </div>
        <button onClick={onEventClose} aria-label="Close" className="text-on-surface-variant hover:text-on-surface">
          <Icon name="close" />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-density-med space-y-6">
        <div className="space-y-2">
          <h3 className="text-label-caps font-label-caps text-on-surface-variant flex items-center gap-2">
            <Icon name="smart_toy" className="text-[14px]" />
            AI Situation Assessment
          </h3>
          <div className="bg-surface-container-low border border-outline-variant p-3 rounded font-reasoning-log text-on-surface leading-tight space-y-3">
            {selectedEvent.analysis?.executive_summary ? (
              <div>
                <div className="text-[10px] font-label-caps text-on-surface-variant mb-1">EXECUTIVE SUMMARY</div>
                <p>{selectedEvent.analysis.executive_summary}</p>
              </div>
            ) : null}
            <ResponseOptions event={selectedEvent} />
            <ExpectedOutcomeMetrics event={selectedEvent} />
            <TopActionsList event={selectedEvent} />
            <SecondaryRisksList event={selectedEvent} />
            <ConfidenceScore score={selectedEvent.analysis?.confidence_score} />
          </div>
        </div>

        <EventMetrics event={selectedEvent} />

        {currentDecision && <CurrentDecision decision={currentDecision} />}

        <Link
          to={`/routes?event=${selectedEvent.id}`}
          className="block text-center border border-primary text-primary py-2 rounded font-label-caps hover:bg-primary/10"
        >
          Find alternative routes
        </Link>
        <Link
          to={`/analysis?event=${selectedEvent.id}`}
          className="block text-center border border-primary text-primary py-2 rounded font-label-caps hover:bg-primary/10"
        >
          Assess the impact
        </Link>
        <Link
          to={`/events/${selectedEvent.id}/report`}
          className="block text-center border border-outline-variant text-on-surface py-2 rounded font-label-caps hover:bg-surface-variant"
        >
          Draft incident report
        </Link>

        <div className="flex gap-2 pt-4 border-t border-outline-variant">
          <button
            onClick={onDecide}
            className="flex-1 bg-primary text-on-primary py-2 rounded font-label-caps font-bold hover:bg-primary/90 transition-colors"
          >
            {currentDecision ? 'View decision' : 'Decide'}
          </button>
          <button
            onClick={onShare}
            aria-label="Copy a short briefing"
            title="Copy a short briefing"
            className="w-10 bg-transparent border border-outline-variant rounded flex items-center justify-center hover:bg-surface-variant transition-colors"
          >
            <Icon name="share" className="text-on-surface" />
          </button>
        </div>
      </div>
    </div>
  )
}
