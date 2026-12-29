import apiClient from './apiClient'
import type { NetworkImpact } from '@/entities/types'

export const impactService = {
  async getImpact(closedPassages: string[]): Promise<NetworkImpact> {
    const params = new URLSearchParams(closedPassages.map((id) => ['closed', id]))
    const response = await apiClient.get<NetworkImpact>('/impact', { params })
    return response.data
  },
}
