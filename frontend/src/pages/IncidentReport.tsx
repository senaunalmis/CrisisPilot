import { useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { IncidentReportForm } from '@/components/events/IncidentReportForm'
import type { IncidentReportDraft } from '@/entities/types'
import { useIncidentReport } from '@/hooks/useIncidentReport'
import { Button, ErrorState, Icon, LoadingState } from '@/shared/ui'

export const IncidentReport = () => {
  const { id = '' } = useParams()
  const draft = useIncidentReport(id)

  if (draft.isLoading) return <LoadingState />
  // A failed refresh in the background must not remove what the person typed.
  if (!draft.data) {
    return <ErrorState message="Failed to prepare the report" onRetry={() => draft.refetch()} />
  }

  return <IncidentReportView key={id} eventId={id} draft={draft.data} />
}

interface IncidentReportViewProps {
  eventId: string
  draft: IncidentReportDraft
}

const IncidentReportView = ({ eventId, draft }: IncidentReportViewProps) => {
  const navigate = useNavigate()
  const [changes, setChanges] = useState<Record<string, string>>({})
  const fields = draft.fields.map((field) => ({ ...field, value: changes[field.key] ?? field.value }))
  const isChanged = fields.some((field, index) => field.value !== draft.fields[index].value)

  const handleClose = () => {
    if (isChanged && !window.confirm('Close the report? What you typed is not saved.')) return
    navigate(`/events?event=${eventId}`)
  }

  return (
    <main className="flex-1 overflow-y-auto">
      {/* Stays in sight, so that the report can be closed from every field. */}
      <header className="sticky top-0 z-10 border-b border-outline-variant bg-surface-container px-gutter py-3">
        <div className="max-w-2xl flex items-start justify-between gap-4">
          <div className="min-w-0">
            <h1 className="text-label-caps font-label-caps text-on-surface">Incident Report Draft</h1>
            <p className="text-sm text-on-surface-variant break-words">{draft.event_title}</p>
          </div>
          <Button variant="outline" size="sm" onClick={handleClose} className="shrink-0">
            <Icon name="close" className="text-base leading-none" />
            Close
          </Button>
        </div>
      </header>
      <div className="max-w-2xl p-gutter space-y-4 box-content">
        <div className="text-xs text-on-surface-variant space-y-1">
          <p>
            CrisisPilot sends nothing. A person completes the draft and sends it, only for a real incident, with the{' '}
            <a href={draft.form_url} target="_blank" rel="noreferrer" className="text-primary hover:underline">
              online form of the NATO Shipping Centre
            </a>
            . The fields below are in the same order.
          </p>
          <p>
            Only the description is filled in, from the news report. AI assessments are left out. What you type is not
            saved and is lost when you leave this page.
          </p>
        </div>
        <IncidentReportForm
          fields={fields}
          onChange={(key, value) => setChanges((current) => ({ ...current, [key]: value }))}
        />
      </div>
    </main>
  )
}
