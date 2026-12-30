import type { NetworkImpact } from './impact.types'
import type { Passage } from './route.types'

/** A saved closure with its key figures. The figures are those of the moment it was saved. */
export interface ScenarioSummary
  extends Pick<NetworkImpact, 'pairs' | 'affected' | 'withoutRoute' | 'medianExtraDays'> {
  id: string
  name: string
  note: string
  savedBy: string
  savedAt: string
  /** The event that led to the scenario */
  event: { id: string; title: string } | null
  closedPassages: Passage[]
}

export interface Scenario extends ScenarioSummary {
  impact: NetworkImpact
}

export interface ScenarioRequest {
  name: string
  note: string
  closed_passages: string[]
  event_id?: string
  saved_by: string
}
