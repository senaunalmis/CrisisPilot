import type { Port } from './route.types'

/** What a closure does to the routes between the busiest container ports */
export interface NetworkImpact {
  closedPassages: string[]
  speedKnots: number
  portCount: number
  /** All port pairs. Every pair counts the same. */
  pairs: number
  /** Pairs whose usual route is closed */
  affected: number
  /** Affected pairs that are left without any sea route */
  withoutRoute: number
  /** null when no affected pair has another route */
  medianExtraDays: number | null
  maxExtraDays: number | null
  /** Pairs whose shortest route uses the passage or cape */
  passages: { id: string; name: string; before: number; after: number }[]
  affectedPortCount: number
  /** The most affected ports first. Not all of them. */
  ports: (Port & { affected: number; withoutRoute: number; medianExtraDays: number | null })[]
  shipmentCount: number
  /** Tracked shipments with a closed passage on the rest of their route */
  shipments: {
    id: string
    name: string
    origin: string
    destination: string
    closedPassagesAhead: string[]
  }[]
}
