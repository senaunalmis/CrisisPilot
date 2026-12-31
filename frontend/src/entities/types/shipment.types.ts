import type { SeaRoute } from './route.types'

export interface PersonalDecision {
  reason: string
}

export interface RecordedDecision extends PersonalDecision {
  decided_at: string
  decided_by: string
}

/** An analyzed event near the rest of the route. */
export interface ShipmentAlert {
  eventId: string
  title: string
  locationName: string
  crisisLevel: string | null
  distanceKm: number
  /** Days until the ship is closest to the event, with the wait before departure */
  daysAhead: number
  /** Ids of the passages on the route that lie near the event */
  affectedPassages: string[]
  /** null until a person has reviewed the alert for the current route */
  review: RecordedDecision | null
}

/** What the destination needs. ISO moments, or null when unknown. */
export interface DeliveryNeeds {
  needed_by: string | null
  stock_until: string | null
}

/** What an arrival means for the destination. Below zero: that many days before. */
export interface Impact {
  arrivesAt: string
  /** Compared with the first plan of the shipment */
  delayDays: number
  daysAfterNeed: number | null
  daysAfterStock: number | null
}

export interface Shipment {
  id: string
  name: string
  origin: { code: string; name: string }
  destination: { code: string; name: string }
  speedKnots: number
  tooLargeForPanama: boolean
  status: 'planned' | 'underway' | 'arrived'
  /** Rises with every route change */
  routeVersion: number
  /** Estimated from the departure time and the speed, [longitude, latitude] */
  position: [number, number]
  /** Start of the first route */
  departedAt: string
  /** Start of the current route */
  startedAt: string
  arrivesAt: string
  neededBy: string | null
  stockUntil: string | null
  /** Of the current route */
  impact: Impact
  /** If the passages near alerts without a review were closed. Its impact is null when no sea route is left. */
  closure: { closedPassages: string[]; impact: Impact | null } | null
  remainingNm: number
  passages: string[]
  /** Ids of the passages on the rest of the route */
  passagesAhead: string[]
  coordinates: [number, number][]
  /** The event that the ship reaches first on top */
  alerts: ShipmentAlert[]
  /** Newest first */
  routeChanges: RecordedDecision[]
}

export interface ShipmentList {
  shipments: Shipment[]
  alertDistanceKm: number
  alertMaxAgeDays: number
}

export interface ShipmentRequest extends DeliveryNeeds {
  name: string
  origin: string
  destination: string
  speed_knots: number
  too_large_for_panama: boolean
  departed_at: string
  closed_passages: string[]
  passages: string[]
}

/** The route that the person saw. The server refuses the decision if it has changed. */
interface SeenRoute {
  route_version: number
}

export interface RerouteRequest extends PersonalDecision, SeenRoute {
  closed_passages: string[]
  passages: string[]
}

export interface AlertReviewRequest extends PersonalDecision, SeenRoute {
  event_id: string
}

export interface RerouteOptions {
  /** Shortest first, compared with the rest of the current route */
  options: (SeaRoute & { impact: Impact })[]
  routeVersion: number
  /** Name of the closed passage that the ship is estimated to be inside of */
  insideClosedPassage: string | null
}
