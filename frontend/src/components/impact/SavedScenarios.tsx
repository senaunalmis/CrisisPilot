import { Link } from 'react-router-dom'
import { useScenarios } from '@/hooks/useScenarios'
import { ErrorState } from '@/shared/ui'
import { ImpactCard } from './ImpactCard'
import { formatExtraDays } from './formatExtraDays'
import { formatShare } from './formatShare'

/** The saved scenarios next to each other, so that they can be compared. */
export const SavedScenarios = () => {
  const scenarios = useScenarios()

  if (scenarios.isLoading) return null
  if (!scenarios.data) {
    return <ErrorState message="Failed to load the saved scenarios" onRetry={() => scenarios.refetch()} />
  }

  return (
    <ImpactCard title="Saved scenarios" note="The figures are those of the moment the scenario was saved.">
      {scenarios.data.length === 0 ? (
        <p className="text-sm text-on-surface">No scenario is saved yet.</p>
      ) : (
        <table className="w-full text-sm text-on-surface text-left">
          <thead>
            <tr className="text-[11px] text-on-surface-variant">
              <th scope="col" className="font-normal pr-2">Scenario</th>
              <th scope="col" className="font-normal pr-2">Closed</th>
              <th scope="col" className="font-normal pr-2 text-right">Lose usual route</th>
              <th scope="col" className="font-normal pr-2 text-right">No route left</th>
              <th scope="col" className="font-normal pr-2 text-right">Typical extra time</th>
              <th scope="col" className="font-normal text-right">Saved</th>
            </tr>
          </thead>
          <tbody>
            {scenarios.data.map((scenario) => (
              <tr key={scenario.id} className="border-t border-outline-variant align-top">
                <th scope="row" className="font-normal py-1 pr-2 break-words">
                  <Link to={`/scenarios/${scenario.id}`} className="text-primary hover:underline">
                    {scenario.name}
                  </Link>
                </th>
                <td className="py-1 pr-2">{scenario.closedPassages.map(({ name }) => name).join(', ')}</td>
                <td className="py-1 pr-2 text-right tabular-nums">{formatShare(scenario)}</td>
                <td className="py-1 pr-2 text-right tabular-nums">{scenario.withoutRoute}</td>
                <td className="py-1 pr-2 text-right tabular-nums whitespace-nowrap">{formatExtraDays(scenario.medianExtraDays)}</td>
                <td className="py-1 text-right whitespace-nowrap">{new Date(scenario.savedAt).toLocaleDateString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </ImpactCard>
  )
}
