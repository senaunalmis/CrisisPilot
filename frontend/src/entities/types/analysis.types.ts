/** EVENT is the analyzed news report. Past events are cited by their id, e.g. EVT-001. */
export const CURRENT_EVENT_SOURCE = 'EVENT'

/** supported: every cited source was given to the model. invalid: it cited a source it was not given. */
export type ClaimStatus = 'supported' | 'assumption' | 'invalid'

export interface CheckedClaim {
  statement: string
  sources: string[]
  status: ClaimStatus
  invalid_sources: string[]
}

export interface CourseOfAction {
  name: string
  description: string
  advantages: string[]
  disadvantages: string[]
  risk: 'Low' | 'Medium' | 'High'
  claims: CheckedClaim[]
}

export interface GroundingSummary {
  claims: number
  supported: number
  assumption: number
  invalid: number
  /** null when there was nothing to check */
  rate: number | null
}

export interface Precedent {
  id: string
  name: string
  start_date: string
  sources: string[]
}
