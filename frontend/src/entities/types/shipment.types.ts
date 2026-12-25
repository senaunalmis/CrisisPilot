import type { SeaRoute } from './route.types'

export interface PersonalDecision {
  reason: string
  decided_by: string
}

export interface RecordedDecision extends PersonalDecision {
  decided_at: string
}

/** An analyzed event near the rest of the route. */
export interface ShipmentAlert {
  eventId: string
  title: string
  locationName: string
  crisisLevel: string | null
  distanceKm: number
  /** Sailing days until the ship is closest to the event */
  daysAhead: number
  /** Ids of the passages on the route that lie near the event */
  affectedPassages: string[]
  /** null until a person has reviewed the alert for the current route */
  review: RecordedDecision | null
}

export interface Shipment {
  id: string
  name: string
  origin: { code: string; name: string }
  destination: { code: string; name: string }
  speedKnots: number
  status: 'planned' | 'underway' | 'arrived'
  /** Estimated from the departure time and the speed, [longitude, latitude] */
  position: [number, number]
  startedAt: string
  arrivesAt: string
  remainingNm: number
  passages: string[]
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

export interface ShipmentRequest {
  name: string
  origin: string
  destination: string
  speed_knots: number
  departed_at: string
  closed_passages: string[]
  passages: string[]
}

export interface RerouteRequest extends PersonalDecision {
  closed_passages: string[]
  passages: string[]
}

export interface AlertReviewRequest extends PersonalDecision {
  event_id: string
}

export interface RerouteOptions {
  /** Shortest first, compared with the rest of the current route */
  options: SeaRoute[]
}
