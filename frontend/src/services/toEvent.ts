import type { Event, EventLocation } from '@/entities/types'

type BackendAnalysis = NonNullable<Event['analysis']> & {
  risk_score?: number
  location?: EventLocation | null
}

export interface BackendEvent {
  _id: string
  event_text: string
  title?: string
  source?: string
  source_url?: string
  created_at: string
  response?: BackendAnalysis
  /** The name of the field in older records */
  analysis?: BackendAnalysis
}

const STATUS_BY_LEVEL: Record<string, Event['status']> = {
  critical: 'critical',
  high: 'elevated',
  medium: 'monitoring',
  low: 'stable',
}

const hasAnyFigure = (figures: Record<string, number | null | undefined>) =>
  Object.values(figures).some((value) => typeof value === 'number')

export const toEvent = (record: BackendEvent): Event => {
  const analysis = record.analysis ?? record.response
  const outcome = analysis?.expected_outcome

  return {
    id: record._id,
    zoneName: record.title ?? record.event_text,
    description: record.event_text,
    source: record.source,
    sourceUrl: record.source_url,
    riskScore: analysis?.risk_score ?? null,
    primaryThreatVector: analysis?.recommended_strategy?.name ?? 'Unknown',
    status: STATUS_BY_LEVEL[analysis?.crisis_level?.toLowerCase() ?? ''] ?? 'monitoring',
    timestamp: record.created_at,
    region: analysis?.location?.name ?? 'Unknown',
    location: analysis?.location ?? null,
    analysis: analysis && {
      ...analysis,
      // Only evidence may give these figures, so they are often all null.
      expected_outcome: outcome && hasAnyFigure(outcome) ? outcome : undefined,
    },
  }
}
