export interface DecisionRequest {
  /** Number of the chosen course of action; null when another action is described */
  course: number | null
  other_action?: string
  reason: string
  decided_by: string
}

/** One entry of the decision log. Entries are never changed or deleted. */
export interface Decision {
  _id: string
  event_id: string
  event_title: string
  /** ISO time in UTC */
  decided_at: string
  decided_by: string
  course: number | null
  course_name: string | null
  other_action: string | null
  reason: string
  recommended_course: number | null
  /** null when the analysis gave no recommendation */
  followed_recommendation: boolean | null
  analysis_model: string | null
  grounding_rate: number | null
}
