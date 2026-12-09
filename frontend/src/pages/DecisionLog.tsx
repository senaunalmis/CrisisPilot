import { Link } from 'react-router-dom'
import { useDecisionLog } from '@/hooks/useDecisions'
import { formatDecision } from '@/components/decisions/DecisionHistory'
import { ErrorState, LoadingState } from '@/shared/ui'

/** Every recorded decision, newest first. Entries are never changed or deleted. */
export const DecisionLog = () => {
  const log = useDecisionLog()

  if (log.isLoading) return <LoadingState />
  if (log.error || !log.data) return <ErrorState message="Failed to load the decision log" onRetry={() => log.refetch()} />

  const decisions = log.data
  const withRecommendation = decisions.filter((item) => item.followed_recommendation !== null)
  const followed = withRecommendation.filter((item) => item.followed_recommendation).length

  return (
    <main className="flex-1 p-gutter overflow-y-auto">
      <h1 className="text-label-caps font-label-caps text-on-surface mb-1">Decision Log</h1>
      <p className="text-xs text-on-surface-variant mb-3">
        {decisions.length} {decisions.length === 1 ? 'decision' : 'decisions'}.
        {withRecommendation.length > 0 &&
          ` The AI recommendation was chosen in ${followed} of ${withRecommendation.length}.`}{' '}
        Entries cannot be changed or deleted.
      </p>
      {decisions.length === 0 ? (
        <p className="text-sm text-on-surface-variant">No decisions yet. Decide on an analyzed event in Live Events.</p>
      ) : (
        <table className="w-full text-xs text-left">
          <thead className="text-[10px] font-label-caps text-on-surface-variant border-b border-outline-variant">
            <tr>
              <th className="py-1 pr-2">TIME (LOCAL)</th>
              <th className="py-1 pr-2">EVENT</th>
              <th className="py-1 pr-2">DECISION</th>
              <th className="py-1 pr-2">REASON</th>
              <th className="py-1 pr-2">BY</th>
              <th className="py-1 pr-2">AI RECOMMENDATION</th>
              <th className="py-1">MODEL</th>
            </tr>
          </thead>
          <tbody>
            {decisions.map((decision) => (
              <tr key={decision._id} className="border-b border-outline-variant align-top text-on-surface">
                <td className="py-1 pr-2 whitespace-nowrap">{new Date(decision.decided_at).toLocaleString()}</td>
                <td className="py-1 pr-2">
                  <Link to={`/events?event=${decision.event_id}`} className="text-primary hover:underline">
                    {decision.event_title}
                  </Link>
                </td>
                <td className="py-1 pr-2">{formatDecision(decision)}</td>
                <td className="py-1 pr-2">{decision.reason}</td>
                <td className="py-1 pr-2">{decision.decided_by}</td>
                <td className="py-1 pr-2">
                  {decision.followed_recommendation === null ? 'None given' : decision.followed_recommendation ? 'Followed' : 'Not followed'}
                </td>
                <td className="py-1">{decision.analysis_model ?? 'Unknown'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </main>
  )
}
