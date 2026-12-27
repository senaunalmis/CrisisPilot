import apiClient from './apiClient'
import type { RouteOptions, RoutePlan, RoutePlanRequest, TrafficReport } from '@/entities/types'

export const routeService = {
  async getOptions(): Promise<RouteOptions> {
    const response = await apiClient.get<RouteOptions>('/routes/options')
    return response.data
  },

  async getAffectedPassages(eventId: string): Promise<string[]> {
    const response = await apiClient.get<{ passages: string[] }>(`/routes/affected-passages/${eventId}`)
    return response.data.passages
  },

  async getTraffic(): Promise<TrafficReport> {
    const response = await apiClient.get<TrafficReport>('/routes/traffic')
    return response.data
  },

  /** With an event, each route also says how close it passes to it. */
  async planRoutes(request: RoutePlanRequest, eventId: string | null): Promise<RoutePlan> {
    const response = await apiClient.post<RoutePlan>('/routes', request, {
      params: eventId ? { event_id: eventId } : undefined,
    })
    return response.data
  },
}
