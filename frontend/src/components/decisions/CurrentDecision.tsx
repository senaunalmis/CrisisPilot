import type { Decision } from '@/entities/types'
import { formatDecision } from '@/utils/eventLabels'

interface CurrentDecisionProps {
  decision: Decision
}

export const CurrentDecision = ({ decision }: CurrentDecisionProps) => (
  <div className="border border-primary rounded p-2 text-xs">
    <div className="text-[10px] font-label-caps text-primary">DECISION</div>
    <p className="text-on-surface font-bold">{formatDecision(decision)}</p>
    <p className="text-on-surface-variant">
      {decision.decided_by}, {new Date(decision.decided_at).toLocaleString()}
    </p>
  </div>
)
