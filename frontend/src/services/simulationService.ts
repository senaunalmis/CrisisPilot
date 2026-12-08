import apiClient from './apiClient'
import type { Simulation, SimulationRequest } from '@/entities/types'

// INCOMPLETE: the backend does not support these calls yet.
// - POST /simulate expects { event: string } and returns an analysis, not a Simulation.
// - GET /simulate/:id does not exist, because simulations are not stored.
export const simulationService = {
  async createSimulation(request: SimulationRequest): Promise<Simulation> {
    const response = await apiClient.post<Simulation>('/simulate', request)
    return response.data
  },

  async getSimulationById(id: string): Promise<Simulation> {
    const response = await apiClient.get<Simulation>(`/simulate/${id}`)
    return response.data
  },
}
