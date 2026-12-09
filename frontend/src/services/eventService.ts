import apiClient from './apiClient'
import type { Event, EventLocation, EventFilters, EventListResponse } from '@/entities/types'

type BackendAnalysis = NonNullable<Event['analysis']> & {
  risk_score?: number
  location?: EventLocation | null
}

// Backend event type
interface BackendEvent {
  _id: string
  event_text: string
  title?: string
  source?: string
  source_url?: string

  analysis?: BackendAnalysis
  response?: BackendAnalysis

  created_at: string
}

interface EventSearchResult {
  event_text: string
}

interface BackendEventListResponse {
  events: BackendEvent[]
}

// Mapper function to convert backend events to frontend Event interface
const mapBackendEventToFrontend = (backendEvent: BackendEvent): Event => {
  const analysis =
    backendEvent.analysis ??
    backendEvent.response

  const level =
      analysis?.crisis_level?.toLowerCase() || ''

    let status: Event['status'] = 'monitoring'

    if (level.includes('critical'))
      status = 'critical'
    else if (level.includes('high'))
      status = 'elevated'
    else if (level.includes('medium'))
      status = 'monitoring'
    else if (level.includes('low'))
      status = 'stable'

  return {
    id: backendEvent._id,
    zoneName: backendEvent.title ?? backendEvent.event_text,
    description: backendEvent.event_text,
    source: backendEvent.source,
    sourceUrl: backendEvent.source_url,
    riskScore: analysis?.risk_score ?? null,
    primaryThreatVector: analysis?.recommended_strategy?.name ?? 'Unknown',
    status,
    timestamp: backendEvent.created_at,
    region: analysis?.location?.name ?? 'Unknown',
    location: analysis?.location ?? null,
    analysis: {
      crisis_level: analysis?.crisis_level,
      executive_summary: analysis?.executive_summary,

      recommended_strategy: {
        name: analysis?.recommended_strategy?.name,
        reason: analysis?.recommended_strategy?.reason,
      },
      // Only evidence may give these figures, so they are often all null. Then
      // nothing is shown instead of three "Unknown" boxes.
      expected_outcome: hasAnyFigure(analysis?.expected_outcome) ? analysis?.expected_outcome : undefined,
      top_actions: analysis?.top_actions,

      secondary_risks: analysis?.secondary_risks,

      confidence_score: analysis?.confidence_score,

      supply_chain_impact: analysis?.supply_chain_impact,

      recommended_hubs: analysis?.recommended_hubs,
      key_facts: analysis?.key_facts,
      courses_of_action: analysis?.courses_of_action,
      recommended_course: analysis?.recommended_course,
      recommendation_reason: analysis?.recommendation_reason,
      grounding: analysis?.grounding,
      precedents: analysis?.precedents,
  },
  }
}

export const eventService = {
  async getEvents(filters?: EventFilters): Promise<EventListResponse> {
    const response = await apiClient.get<BackendEventListResponse>('/events', { params: filters })
    
    // Map backend events to frontend format
    const events = response.data.events.map(mapBackendEventToFrontend)

    // Apply client-side filtering if needed (can be moved to backend later)
    let filteredEvents = [...events]
    
    if (filters?.status) {
      filteredEvents = filteredEvents.filter(e => e.status === filters.status)
    }
    if (filters?.region) {
      filteredEvents = filteredEvents.filter(e => e.region === filters.region)
    }
    if (filters?.minRiskScore) {
      filteredEvents = filteredEvents.filter(e => e.riskScore !== null && e.riskScore >= filters.minRiskScore!)
    }
    if (filters?.maxRiskScore) {
      filteredEvents = filteredEvents.filter(e => e.riskScore !== null && e.riskScore <= filters.maxRiskScore!)
    }
    
    return {
      events: filteredEvents,
      total: filteredEvents.length,
      page: 1,
      pageSize: filteredEvents.length,
    }
  },

  async getEventById(id: string): Promise<Event> {
    const response = await apiClient.get<BackendEvent>(`/events/${id}`)
    return mapBackendEventToFrontend(response.data)
  },

  async searchEvents(query: string): Promise<EventSearchResult[]> {
  const response = await apiClient.get<{ results: EventSearchResult[] }>(
    `/events/search?q=${encodeURIComponent(query)}`
  )

  return response.data.results
},
}

const hasAnyFigure = (figures?: Record<string, number | null | undefined>) =>
  figures !== undefined && Object.values(figures).some((value) => value !== null && value !== undefined)
