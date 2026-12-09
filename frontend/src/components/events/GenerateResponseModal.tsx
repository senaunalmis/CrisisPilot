import { Modal } from '@/shared/ui/Modal'
import { ExpectedOutcomeMetrics } from './ExpectedOutcomeMetrics'
import { TopActionsList } from './TopActionsList'
import { SecondaryRisksList } from './SecondaryRisksList'
import { CoursesOfAction } from './CoursesOfAction'
import { DecisionForm } from '@/components/decisions/DecisionForm'
import { DecisionHistory } from '@/components/decisions/DecisionHistory'
import { useEventDecisions } from '@/hooks/useDecisions'
import type { Event } from '@/entities/types'

interface GenerateResponseModalProps {
  isOpen: boolean
  onClose: () => void
  selectedEvent: Event | null
}

export const GenerateResponseModal = ({ isOpen, onClose, selectedEvent }: GenerateResponseModalProps) => {
  const decisions = useEventDecisions(selectedEvent?.id)
  if (!selectedEvent) return null
  const courses = selectedEvent.analysis?.courses_of_action ?? []

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Decide on the Response"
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
        <DecisionHistory decisions={decisions.data ?? []} />
        {courses.length > 0 ? (
          <DecisionForm
            eventId={selectedEvent.id}
            courses={courses}
            recommendedCourse={selectedEvent.analysis?.recommended_course}
          />
        ) : (
          <p className="text-sm text-on-surface-variant border-t border-outline-variant pt-3">
            This analysis was made before courses of action existed. Analyze the event again to decide on it.
          </p>
        )}
      </div>
    </Modal>
  )
}
