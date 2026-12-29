import { Link } from 'react-router-dom'
import type { NetworkImpact } from '@/entities/types'

/** Warns that a closure without effect on the large ports can still cut off smaller ones. */
export const UnusedPassagesNote = ({ impact }: { impact: NetworkImpact }) => {
  const unusedNames = impact.passages
    .filter(({ id, before }) => before === 0 && impact.closedPassages.includes(id))
    .map(({ name }) => name)
  if (unusedNames.length === 0) return null

  return (
    <p role="note" className="text-sm text-[#d29922]">
      The figures leave out the effect of closing {unusedNames.join(' and ')}: no usual route between the{' '}
      {impact.portCount} ports goes through there. Other ports can still be cut off, for example those of the Black Sea
      if the Bosporus closes. Check them in the{' '}
      <Link to="/routes" className="underline">
        Route Planner
      </Link>
      .
    </p>
  )
}
