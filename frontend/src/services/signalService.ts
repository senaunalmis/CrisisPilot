import apiClient from './apiClient'
import type { SignalListResponse } from '@/entities/types'

// These calls wait for news sites or the AI model, which can retry when busy.
const SLOW_REQUEST = { timeout: 120000 }

export const signalService = {
  async getSignals(): Promise<SignalListResponse> {
    const response = await apiClient.get<SignalListResponse>('/signals')
    return response.data
  },

  async refreshSignals(): Promise<SignalListResponse> {
    const response = await apiClient.post<SignalListResponse>('/signals/refresh', null, SLOW_REQUEST)
    return response.data
  },

  async analyzeSignal(id: string): Promise<string> {
    const response = await apiClient.post<{ eventId: string }>(`/signals/${id}/analyze`, null, SLOW_REQUEST)
    return response.data.eventId
  },
}
