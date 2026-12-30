import apiClient from './apiClient'
import type { Scenario, ScenarioRequest, ScenarioSummary } from '@/entities/types'

export const scenarioService = {
  async save(request: ScenarioRequest): Promise<ScenarioSummary> {
    const response = await apiClient.post<ScenarioSummary>('/scenarios', request)
    return response.data
  },

  /** Newest first */
  async list(): Promise<ScenarioSummary[]> {
    const response = await apiClient.get<{ scenarios: ScenarioSummary[] }>('/scenarios')
    return response.data.scenarios
  },

  async open(id: string): Promise<Scenario> {
    const response = await apiClient.get<Scenario>(`/scenarios/${id}`)
    return response.data
  },
}
