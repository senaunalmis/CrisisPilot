import { Modal } from '@/shared/ui/Modal'
import { ExpectedOutcomeMetrics } from './ExpectedOutcomeMetrics'
import { TopActionsList } from './TopActionsList'
import { SecondaryRisksList } from './SecondaryRisksList'
import { CoursesOfAction } from './CoursesOfAction'
import type { Event } from '@/entities/types'

interface GenerateResponseModalProps {
  isOpen: boolean
  onClose: () => void
  selectedEvent: Event | null
}

export const GenerateResponseModal = ({ isOpen, onClose, selectedEvent }: GenerateResponseModalProps) => {
  if (!selectedEvent) return null

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Operational Response Plan"
    >
      <div className="space-y-4">
        <div>
          <div className="text-[10px] font-label-caps text-on-surface-variant mb-1">EVENT NAME</div>
          <p className="text-on-surface font-bold">{selectedEvent.zoneName}</p>
        </div>
        {selectedEvent.analysis?.courses_of_action?.length ? (
          <CoursesOfAction event={selectedEvent} />
        ) : (
          <div>
            <div className="text-[10px] font-label-caps text-on-surface-variant mb-1">RECOMMENDED STRATEGY</div>
            <p className="text-on-surface">{selectedEvent.analysis?.recommended_strategy?.name || selectedEvent.primaryThreatVector}</p>
            {selectedEvent.analysis?.recommended_strategy?.reason && (
              <p className="text-on-surface-variant text-sm mt-1">{selectedEvent.analysis.recommended_strategy.reason}</p>
            )}
          </div>
        )}
        {/* Each list below brings its own heading. */}
        <ExpectedOutcomeMetrics event={selectedEvent} />
        <TopActionsList event={selectedEvent} />
        <SecondaryRisksList event={selectedEvent} />
      </div>
    </Modal>
  )
}
