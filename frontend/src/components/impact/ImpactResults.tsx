import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import type { NetworkImpact } from '@/entities/types'
import { Card } from '@/shared/ui'

const formatDays = (days: number | null) => (days === null ? '–' : `+${days.toFixed(1)} days`)

const Figure = ({ label, value, note }: { label: string; value: string; note: string }) => (
  <Card className="p-density-med">
    <div className="text-[11px] text-on-surface-variant">{label}</div>
    <div className="text-2xl font-bold text-on-surface tabular-nums">{value}</div>
    <div className="text-[11px] text-on-surface-variant">{note}</div>
  </Card>
)

const Section = ({ title, note, children }: { title: string; note: string; children: ReactNode }) => (
  <Card className="p-density-med space-y-2">
    <h2 className="text-label-caps font-label-caps text-on-surface">{title}</h2>
    <p className="text-[11px] text-on-surface-variant">{note}</p>
    {children}
  </Card>
)

export const ImpactResults = ({ impact }: { impact: NetworkImpact }) => {
  const percent = Math.round((impact.affected / impact.pairs) * 100)
  const changed = impact.passages
    .filter((passage) => passage.before !== passage.after)
    .sort((a, b) => b.after - b.before - (a.after - a.before))

  return (
    <div className="space-y-gutter">
      <div className="grid grid-cols-2 xl:grid-cols-4 gap-gutter">
        <Figure
          label="Connections that lose their usual route"
          value={`${percent}%`}
          note={`${impact.affected} of ${impact.pairs} port pairs`}
        />
        <Figure label="Left without any sea route" value={`${impact.withoutRoute}`} note="port pairs" />
        <Figure
          label="Typical extra sailing time"
          value={formatDays(impact.medianExtraDays)}
          note={
            impact.medianExtraDays === null
              ? 'no affected pair has another route'
              : `median at ${impact.speedKnots} knots, longest ${formatDays(impact.maxExtraDays)}`
          }
        />
        <Figure
          label="Your shipments affected"
          value={`${impact.shipments.length}`}
          note={`of ${impact.shipmentCount} tracked`}
        />
      </div>

      <div className="grid xl:grid-cols-2 gap-gutter items-start">
        <Section
          title="Where the routes move"
          note="Port pairs whose shortest route uses the passage, before and after the closure."
        >
          {changed.length === 0 ? (
            <p className="text-sm text-on-surface">No route between these ports changes.</p>
          ) : (
            <table className="w-full text-sm text-on-surface">
              <thead>
                <tr className="text-[11px] text-on-surface-variant">
                  <th scope="col" className="text-left font-normal">Passage or cape</th>
                  <th scope="col" className="text-right font-normal">Before</th>
                  <th scope="col" className="text-right font-normal">After</th>
                  <th scope="col" className="text-right font-normal">Change</th>
                </tr>
              </thead>
              <tbody>
                {changed.map(({ id, name, before, after }) => (
                  <tr key={id} className="border-t border-outline-variant">
                    <th scope="row" className="text-left font-normal py-1">
                      {name}
                      {impact.closedPassages.includes(id) && ' (closed)'}
                    </th>
                    <td className="text-right tabular-nums">{before}</td>
                    <td className="text-right tabular-nums">{after}</td>
                    <td className="text-right tabular-nums">{after > before ? `+${after - before}` : `−${before - after}`}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Section>

        <Section
          title="Most affected ports"
          note={`${impact.affectedPortCount} of ${impact.portCount} ports lose at least one usual route. Each port has ${impact.portCount - 1} connections.`}
        >
          {impact.ports.length > 0 && (
            <table className="w-full text-sm text-on-surface">
              <thead>
                <tr className="text-[11px] text-on-surface-variant">
                  <th scope="col" className="text-left font-normal">Port</th>
                  <th scope="col" className="text-right font-normal">Affected</th>
                  <th scope="col" className="text-right font-normal">No route</th>
                  <th scope="col" className="text-right font-normal">Median extra</th>
                </tr>
              </thead>
              <tbody>
                {impact.ports.map((port) => (
                  <tr key={port.code} className="border-t border-outline-variant">
                    <th scope="row" className="text-left font-normal py-1">
                      {port.name}, {port.country}
                    </th>
                    <td className="text-right tabular-nums">{port.affected}</td>
                    <td className="text-right tabular-nums">{port.withoutRoute}</td>
                    <td className="text-right tabular-nums">{formatDays(port.medianExtraDays)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Section>
      </div>

      <Section
        title="Your shipments"
        note="Tracked shipments with a closed passage on the rest of their planned route. Positions are estimated."
      >
        {impact.shipments.length === 0 ? (
          <p className="text-sm text-on-surface">
            {impact.shipmentCount === 0 ? 'No shipments are tracked.' : 'None of your tracked shipments is affected.'}
          </p>
        ) : (
          <ul className="space-y-2 text-sm text-on-surface">
            {impact.shipments.map((shipment) => (
              <li key={shipment.id}>
                <Link to={`/shipments?shipment=${shipment.id}`} className="text-primary hover:underline">
                  {shipment.name}
                </Link>{' '}
                {shipment.origin} → {shipment.destination}, through {shipment.closedPassagesAhead.join(', ')}
              </li>
            ))}
          </ul>
        )}
      </Section>

      <p className="text-[11px] text-on-surface-variant">
        Calculated from the shipping lane network, not by the AI. Every pair of the {impact.portCount} busiest container
        ports of 2024 (Lloyd&apos;s List) counts the same, so the figures show how far a closure reaches, not how much
        trade it affects. Ship size, canal capacity, port time and cost are not considered: the largest ships do not fit
        through the Panama Canal, even where it is the shortest way.
      </p>
    </div>
  )
}
