/** A news item that may become an event once an analyst sends it to analysis. */
export interface Signal {
  _id: string
  source: string
  title: string
  summary: string
  link: string
  published_at: string
  /** null while the AI filter has not assessed the item */
  relevant: boolean | null
  /** null until the item has been analyzed */
  event_id: string | null
}

export interface SignalListResponse {
  signals: Signal[]
  checkedAt: string | null
  failedSources: string[]
  filterFailed: boolean
}
