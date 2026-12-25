import type { Passage, Port, SeaRoute } from './route.types'
import type { Shipment, ShipmentAlert } from './shipment.types'

interface PortMention {
  name: string
  country: string | null
  /** Set when the person picked one of several ports */
  code: string | null
}

/** What was understood. It is sent back, so that the next message can build on it. */
export interface AssistantQuery {
  intent: 'route' | 'shipments' | 'events' | 'other'
  origin: PortMention | null
  destination: PortMention | null
  closed_passages: string[]
  speed_knots: number | null
}

type PortField = 'origin' | 'destination'

export type RouteSummary = Omit<SeaRoute, 'coordinates'> & {
  /** Analyzed events near the route */
  events: ShipmentAlert[]
}

export interface RouteAnswer {
  type: 'route'
  origin: Port
  destination: Port
  closedPassages: Passage[]
  speedKnots: number
  isSpeedAssumed: boolean
  isUsualOpen: boolean
  usual: RouteSummary
  alternatives: RouteSummary[]
  eventDistanceKm: number
}

export interface ChoosePortAnswer {
  type: 'choosePort'
  field: PortField
  name: string
  choices: Port[]
}

export interface ShipmentsAnswer {
  type: 'shipments'
  shipments: {
    id: string
    name: string
    origin: string
    destination: string
    status: Shipment['status']
    arrivesAt: string
    openAlerts: string[]
  }[]
}

export interface EventsAnswer {
  type: 'events'
  total: number
  maxAgeDays: number
  events: {
    id: string
    title: string
    locationName: string | null
    crisisLevel: string | null
    riskScore: number | null
  }[]
}

export type AssistantAnswer =
  | RouteAnswer
  | ChoosePortAnswer
  | ShipmentsAnswer
  | EventsAnswer
  | { type: 'missingPorts'; missing: PortField[] }
  | { type: 'problem'; message: string }
  | { type: 'help' }

export interface AssistantReply {
  query: AssistantQuery
  answer: AssistantAnswer
}
