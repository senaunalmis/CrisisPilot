import type { NetworkImpact } from '@/entities/types'
import { AffectedPorts } from './AffectedPorts'
import { AffectedShipments } from './AffectedShipments'
import { KeyFigures } from './KeyFigures'
import { PassageUse } from './PassageUse'
import { UnusedPassagesNote } from './UnusedPassagesNote'

export const ImpactResults = ({ impact }: { impact: NetworkImpact }) => (
  <div className="space-y-gutter">
    <UnusedPassagesNote impact={impact} />
    <KeyFigures impact={impact} />
    <div className="grid xl:grid-cols-2 gap-gutter items-start">
      <PassageUse impact={impact} />
      <AffectedPorts impact={impact} />
    </div>
    <AffectedShipments impact={impact} />
    <p className="text-[11px] text-on-surface-variant">
      Calculated from the shipping lane network, not by the AI. Every pair of the {impact.portCount} busiest container
      ports of 2024 (Lloyd&apos;s List) counts the same, so the figures show how far a closure reaches, not how much
      trade it affects. Ship size, canal capacity, port time and cost are not considered: the largest ships do not fit
      through the Panama Canal, even where it is the shortest way.
    </p>
  </div>
)
