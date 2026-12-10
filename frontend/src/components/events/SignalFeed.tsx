import { Icon } from '@/shared/ui'
import { useAnalyzeSignal, useAnalyzingSignalIds, useFailedSignalIds, useRefreshSignals, useSignals } from '@/hooks/useSignals'

interface SignalFeedProps {
  onEventOpen: (eventId: string) => void
}

/** Live news. The analyst decides which item is analyzed. */
export const SignalFeed = ({ onEventOpen }: SignalFeedProps) => {
  const { data, isLoading, error } = useSignals()
  const refresh = useRefreshSignals()
  const analyze = useAnalyzeSignal()
  const analyzingIds = useAnalyzingSignalIds()
  const failedIds = useFailedSignalIds()

  const signals = data?.signals ?? []
  // A failure counts until the item is analyzed or being analyzed again.
  const hasFailedAnalysis = signals.some(
    (signal) => failedIds.includes(signal._id) && !signal.event_id && !analyzingIds.includes(signal._id)
  )
  const problems = [
    error && 'News could not be loaded.',
    refresh.error && 'The news check failed.',
    hasFailedAnalysis && 'An analysis failed. Try again in a moment.',
    data?.failedSources.length && `Not reachable: ${data.failedSources.join(', ')}`,
    data?.filterFailed && 'The AI filter was not available. Some items are not assessed.',
  ].filter(Boolean)

  return (
    <div className="flex-1 flex flex-col min-h-0">
      <div className="px-density-med py-2 border-b border-outline-variant flex justify-between items-center text-[11px] text-on-surface-variant">
        <span>
          {data?.checkedAt ? `Checked ${new Date(data.checkedAt).toLocaleTimeString()}` : 'Not checked yet'}
        </span>
        <button
          onClick={() => refresh.mutate()}
          disabled={refresh.isPending}
          className="flex items-center gap-1 text-primary hover:underline disabled:opacity-50"
        >
          <Icon name="refresh" className="text-[14px]" />
          {refresh.isPending ? 'Checking...' : 'Check now'}
        </button>
      </div>

      {analyzingIds.length > 0 && (
        <p role="status" className="px-density-med py-1 text-[11px] text-primary">
          Analyzing. This usually takes one to two minutes; you can leave this page meanwhile.
        </p>
      )}
      {problems.map((problem) => (
        <p key={String(problem)} role="alert" className="px-density-med py-1 text-[11px] text-[#d29922]">
          {problem}
        </p>
      ))}

      <div className="flex-1 overflow-y-auto p-density-high space-y-2">
        {signals.length === 0 && (
          <p className="text-on-surface-variant text-sm p-2">
            {isLoading ? 'Loading news...' : 'No disruption news found.'}
          </p>
        )}
        {signals.map((signal) => {
          const isAnalyzing = analyzingIds.includes(signal._id)
          const eventId = signal.event_id

          return (
            <article key={signal._id} className="p-density-med rounded bg-surface-container border border-outline-variant">
              <div className="flex justify-between gap-2 text-[11px] text-on-surface-variant mb-1">
                <span>{signal.source}</span>
                <span>{new Date(signal.published_at).toLocaleString([], { dateStyle: 'short', timeStyle: 'short' })}</span>
              </div>
              <a
                href={signal.link}
                target="_blank"
                rel="noreferrer"
                className="text-body-sm font-bold text-on-surface hover:underline"
              >
                {signal.title}
              </a>
              <div className="flex justify-between items-center mt-2">
                <span className="text-[11px] text-on-surface-variant">
                  {signal.relevant === null && 'Not assessed'}
                </span>
                {eventId ? (
                  <button onClick={() => onEventOpen(eventId)} className="text-[11px] text-[#238636] hover:underline">
                    View analysis
                  </button>
                ) : (
                  <button
                    onClick={() => analyze.mutate(signal._id, { onSuccess: onEventOpen })}
                    disabled={analyzingIds.length > 0}
                    className="text-[11px] px-2 py-1 rounded border border-primary text-primary hover:bg-primary/10 disabled:opacity-50"
                  >
                    {isAnalyzing ? 'Analyzing...' : 'Analyze'}
                  </button>
                )}
              </div>
            </article>
          )
        })}
      </div>
    </div>
  )
}
