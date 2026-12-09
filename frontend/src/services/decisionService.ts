import apiClient from './apiClient'
import type { Decision, DecisionRequest } from '@/entities/types'

export const decisionService = {
  async record(eventId: string, request: DecisionRequest): Promise<Decision> {
    const response = await apiClient.post<Decision>(`/events/${eventId}/decisions`, request)
    return response.data
  },

  /** Newest first; the first one is the current decision. */
  async forEvent(eventId: string): Promise<Decision[]> {
    const response = await apiClient.get<{ decisions: Decision[] }>(`/events/${eventId}/decisions`)
    return response.data.decisions
  },

  async log(): Promise<Decision[]> {
    const response = await apiClient.get<{ decisions: Decision[] }>('/decisions')
    return response.data.decisions
  },
}
