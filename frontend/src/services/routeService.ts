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

  async planRoutes(request: RoutePlanRequest): Promise<RoutePlan> {
    const response = await apiClient.post<RoutePlan>('/routes', request)
    return response.data
  },
}
