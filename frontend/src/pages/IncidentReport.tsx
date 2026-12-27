import { Link, useParams } from 'react-router-dom'
import { IncidentReportForm } from '@/components/events/IncidentReportForm'
import { useIncidentReport } from '@/hooks/useIncidentReport'
import { ErrorState, LoadingState } from '@/shared/ui'

export const IncidentReport = () => {
  const { id = '' } = useParams()
  const draft = useIncidentReport(id)

  if (draft.isLoading) return <LoadingState />
  // A failed refresh in the background must not remove what the person typed.
  if (!draft.data) {
    return <ErrorState message="Failed to prepare the report" onRetry={() => draft.refetch()} />
  }

  return (
    <main className="flex-1 p-gutter overflow-y-auto">
      <div className="max-w-2xl space-y-4">
        <div>
          <h1 className="text-label-caps font-label-caps text-on-surface mb-1">Incident Report Draft</h1>
          <Link to={`/events?event=${id}`} className="text-sm text-primary hover:underline">
            {draft.data.event_title}
          </Link>
        </div>
        <div className="text-xs text-on-surface-variant space-y-1">
          <p>
            CrisisPilot sends nothing. A person completes the draft and sends it, only for a real incident, with the{' '}
            <a href={draft.data.form_url} target="_blank" rel="noreferrer" className="text-primary hover:underline">
              online form of the NATO Shipping Centre
            </a>
            . The fields below are in the same order.
          </p>
          <p>
            Only the description is filled in, from the news report. AI assessments are left out. What you type is not
            saved and is lost when you leave this page.
          </p>
        </div>
        <IncidentReportForm key={id} draft={draft.data} />
      </div>
    </main>
  )
}
