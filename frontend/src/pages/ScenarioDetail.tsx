import { Link, useParams } from 'react-router-dom'
import { ImpactResults } from '@/components/impact/ImpactResults'
import type { Scenario } from '@/entities/types'
import { useScenario } from '@/hooks/useScenarios'
import { ButtonLink, ErrorState, Icon, LoadingState } from '@/shared/ui'

/** Opens the same closure on the Impact Analysis page, where it is calculated again. */
const getRecalculationLink = ({ closedPassages, event }: Scenario) => {
  const params = new URLSearchParams(closedPassages.map(({ id }) => ['closed', id]))
  if (event) params.set('event', event.id)
  return `/analysis?${params}`
}

/** A saved scenario with the figures of the moment it was saved. */
export const ScenarioDetail = () => {
  const { id = '' } = useParams<{ id: string }>()
  const { data: scenario, isLoading, refetch } = useScenario(id)

  if (isLoading) return <LoadingState />
  if (!scenario) return <ErrorState message="Failed to load the scenario" onRetry={() => refetch()} />

  return (
    <main className="flex-1 min-w-0 p-gutter overflow-y-auto space-y-gutter">
      <header className="space-y-1">
        <div className="flex flex-wrap justify-between gap-2 pb-2">
          <ButtonLink to="/analysis" variant="outline" size="sm">
            <Icon name="arrow_back" className="text-base leading-none" />
            Impact Analysis
          </ButtonLink>
          <ButtonLink to={getRecalculationLink(scenario)} size="sm">
            <Icon name="refresh" className="text-base leading-none" />
            Calculate again with today&apos;s shipments
          </ButtonLink>
        </div>
        <h1 className="text-headline-md font-headline-md font-bold text-on-surface break-words">{scenario.name}</h1>
        <p className="text-sm text-on-surface">
          Closed: {scenario.closedPassages.map(({ name }) => name).join(', ')}
        </p>
        {scenario.event && (
          <p className="text-sm text-on-surface">
            Event:{' '}
            <Link to={`/events?event=${scenario.event.id}`} className="text-primary hover:underline">
              {scenario.event.title}
            </Link>
          </p>
        )}
        {scenario.note && <p className="text-sm text-on-surface whitespace-pre-wrap break-words">{scenario.note}</p>}
        <p className="text-xs text-on-surface-variant">
          Saved by {scenario.savedBy} on {new Date(scenario.savedAt).toLocaleString()}. The figures are those of that
          moment.
        </p>
      </header>
      <ImpactResults impact={scenario.impact} />
    </main>
  )
}
