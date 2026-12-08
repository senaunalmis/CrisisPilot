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

export interface RoutePlanRequest {
  origin: string
  destination: string
  closed_passages: string[]
  speed_knots: number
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
}

export interface RoutePlan {
  usual: SeaRoute
  isUsualOpen: boolean
  /** Shortest first. Empty when the closed passages leave no sea route. */
  alternatives: SeaRoute[]
}
