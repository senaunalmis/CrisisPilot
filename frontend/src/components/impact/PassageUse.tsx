import type { NetworkImpact } from '@/entities/types'
import { FigureTable } from './FigureTable'
import { ImpactCard } from './ImpactCard'

const formatChange = (change: number) => (change > 0 ? `+${change}` : `−${-change}`)

export const PassageUse = ({ impact }: { impact: NetworkImpact }) => {
  const rows = impact.passages
    .map((passage) => ({ ...passage, change: passage.after - passage.before }))
    .filter(({ change }) => change !== 0)
    .sort((a, b) => b.change - a.change)
    .map(({ id, name, before, after, change }) => ({
      id,
      name: impact.closedPassages.includes(id) ? `${name} (closed)` : name,
      figures: [before, after, formatChange(change)],
    }))

  return (
    <ImpactCard
      title="Where the routes move"
      note="Port pairs whose shortest route uses the passage, before and after the closure."
    >
      {rows.length === 0 ? (
        <p className="text-sm text-on-surface">No route between these ports changes.</p>
      ) : (
        <FigureTable columns={['Passage or cape', 'Before', 'After', 'Change']} rows={rows} />
      )}
    </ImpactCard>
  )
}
