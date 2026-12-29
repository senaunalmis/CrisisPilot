import type { NetworkImpact } from '@/entities/types'
import { FigureTable } from './FigureTable'
import { ImpactCard } from './ImpactCard'
import { formatExtraDays } from './formatExtraDays'

export const AffectedPorts = ({ impact }: { impact: NetworkImpact }) => {
  const { affectedPortCount, portCount, ports } = impact
  const rows = ports.map((port) => ({
    id: port.code,
    name: `${port.name}, ${port.country}`,
    figures: [port.affected, port.withoutRoute, formatExtraDays(port.medianExtraDays)],
  }))

  return (
    <ImpactCard
      title="Most affected ports"
      note={`${affectedPortCount} of ${portCount} ports lose at least one usual route. Each port has ${portCount - 1} connections.`}
    >
      {rows.length > 0 && <FigureTable columns={['Port', 'Affected', 'No route', 'Median extra']} rows={rows} />}
    </ImpactCard>
  )
}
