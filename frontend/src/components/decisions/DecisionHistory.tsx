import type { Decision } from '@/entities/types'

export const formatDecision = (decision: Decision) =>
  decision.course !== null ? `Course ${decision.course}: ${decision.course_name}` : `Other: ${decision.other_action}`

interface DecisionHistoryProps {
  decisions: Decision[]
}

/** Decisions on one event, newest first. */
export const DecisionHistory = ({ decisions }: DecisionHistoryProps) => {
  if (decisions.length === 0) return null

  return (
    <div className="space-y-2">
      <div className="text-[10px] font-label-caps text-on-surface-variant">DECISION LOG</div>
      <ul className="space-y-2">
        {decisions.map((decision, index) => (
          <li
            key={decision._id}
            className={`p-2 rounded border text-xs ${index === 0 ? 'border-primary' : 'border-outline-variant opacity-70'}`}
          >
            <div className="flex justify-between gap-2">
              <span className="font-bold text-on-surface">{formatDecision(decision)}</span>
              <span className="text-on-surface-variant whitespace-nowrap">{index === 0 ? 'CURRENT' : 'REPLACED'}</span>
            </div>
            <p className="text-on-surface-variant mt-0.5">{decision.reason}</p>
            <p className="text-[10px] text-on-surface-variant mt-0.5">
              {decision.decided_by}, {new Date(decision.decided_at).toLocaleString()}
              {decision.followed_recommendation === false && ' · differs from the AI recommendation'}
            </p>
          </li>
        ))}
      </ul>
    </div>
  )
}
