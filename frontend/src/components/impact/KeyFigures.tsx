import type { NetworkImpact } from '@/entities/types'
import { Card } from '@/shared/ui'
import { formatExtraDays } from './formatExtraDays'
import { formatShare } from './formatShare'

const describeExtraTime = ({ affected, medianExtraDays, maxExtraDays, speedKnots }: NetworkImpact) => {
  if (affected === 0) return 'no usual route is closed'
  if (medianExtraDays === null) return 'no affected pair has another route'
  return `median at ${speedKnots} knots, longest ${formatExtraDays(maxExtraDays)}`
}

export const KeyFigures = ({ impact }: { impact: NetworkImpact }) => {
  const figures = [
    {
      label: 'Connections that lose their usual route',
      value: formatShare(impact),
      note: `${impact.affected} of ${impact.pairs} port pairs`,
    },
    { label: 'Left without any sea route', value: impact.withoutRoute, note: 'port pairs' },
    {
      label: 'Typical extra sailing time',
      value: formatExtraDays(impact.medianExtraDays),
      note: describeExtraTime(impact),
    },
    { label: 'Your shipments affected', value: impact.shipments.length, note: `of ${impact.shipmentCount} tracked` },
  ]

  return (
    <div className="grid grid-cols-2 xl:grid-cols-4 gap-gutter">
      {figures.map(({ label, value, note }) => (
        <Card key={label} className="p-density-med">
          <div className="text-[11px] text-on-surface-variant">{label}</div>
          <div className="text-2xl font-bold text-on-surface tabular-nums">{value}</div>
          <div className="text-[11px] text-on-surface-variant">{note}</div>
        </Card>
      ))}
    </div>
  )
}
