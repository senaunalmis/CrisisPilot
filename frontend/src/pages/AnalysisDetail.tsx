import { useParams } from 'react-router-dom'
import { useEvent } from '@/hooks/useEvents'
import { ExpectedOutcomeMetrics } from '@/components/events/ExpectedOutcomeMetrics'
import { TopActionsList } from '@/components/events/TopActionsList'
import { SecondaryRisksList } from '@/components/events/SecondaryRisksList'
import { Card, LoadingState, ErrorState } from '@/shared/ui'
import { formatMetric } from '@/utils/formatMetric'

export const AnalysisDetail = () => {
  const { id } = useParams<{ id: string }>()
  const { data: event, isLoading, error } = useEvent(id || '')

  if (isLoading) return <LoadingState />
  if (error || !event) return <ErrorState message="Failed to load analysis" />

  const { analysis } = event
  // A figure without evidence is left out.
  const metrics = [
    { label: 'Risk Score', value: event.riskScore, suffix: '' },
    { label: "Model's own confidence", value: analysis?.confidence_score, suffix: '%' },
    { label: 'Delay', value: analysis?.supply_chain_impact?.delay_days, suffix: ' days' },
    { label: 'Cost Increase', value: analysis?.supply_chain_impact?.cost_increase_percent, suffix: '%' },
  ].filter(({ value }) => typeof value === 'number')

  return (
    <main className="flex-1 p-gutter overflow-y-auto">
      <div className="mb-6">
        <h1 className="text-headline-md font-headline-md font-bold text-on-surface">Analysis Details</h1>
        <p className="text-on-surface-variant text-sm mt-1">{event.zoneName}</p>
      </div>

      <Card className="p-density-med mb-6">
        <div className="text-label-caps font-label-caps text-on-surface-variant uppercase tracking-widest mb-2">
          Summary
        </div>
        <p className="text-on-surface text-sm">{analysis?.executive_summary ?? 'No summary available'}</p>
      </Card>

      <div className="grid grid-cols-4 gap-gutter mb-6">
        {metrics.map(({ label, value, suffix }) => (
          <Card key={label} className="p-density-med">
            <div className="text-label-caps font-label-caps text-on-surface-variant uppercase tracking-widest mb-2">
              {label}
            </div>
            <div className="text-2xl font-bold text-on-surface">{formatMetric(value, { suffix })}</div>
          </Card>
        ))}
      </div>

      <Card className="p-density-med space-y-6">
        <ExpectedOutcomeMetrics event={event} />
        <TopActionsList event={event} />
        <SecondaryRisksList event={event} />
      </Card>
    </main>
  )
}
