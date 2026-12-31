export interface Port {
  code: string
  name: string
  country: string
}

export interface Passage {
  id: string
  name: string
}

export interface RouteOptions {
  ports: Port[]
  passages: Passage[]
}

/** Observed ships in the last week with data */
export interface PassageTraffic {
  shipsPerDay: number
  referencePerDay: number
  /** Compared with the reference period */
  changePercent: number
  /** Compared with the same week a year ago. null when there is nothing to compare with. */
  yearAgoChangePercent: number | null
  isLow: boolean
}

export interface TrafficReport {
  receivedAt: string
  /** PortWatch has not answered for more than a day */
  isOutdated: boolean
  from: string
  to: string
  referenceFrom: string
  referenceTo: string
  lowTrafficPercent: number
  /** By passage id. A passage without data is missing. */
  passages: Record<string, PassageTraffic>
}

export interface RoutePlanRequest {
  origin: string
  destination: string
  closed_passages: string[]
  speed_knots: number
  /** The ship does not fit through the Panama Canal, so no route goes through it */
  too_large_for_panama: boolean
}

export interface SeaRoute {
  distanceNm: number
  days: number
  /** Compared with the usual route */
  extraNm: number
  extraDays: number
  passages: string[]
  /** [longitude, latitude] */
  coordinates: [number, number][]
  /** Only when planned for an event. Null when the route does not come within 300 km of it. */
  eventDistanceKm?: number | null
}

export interface RoutePlan {
  usual: SeaRoute
  isUsualOpen: boolean
  /** Shortest first. Empty when the closed passages leave no sea route. */
  alternatives: SeaRoute[]
}
