import apiClient from './apiClient'
import type { IncidentReportDraft } from '@/entities/types'

export const incidentReportService = {
  async getDraft(eventId: string): Promise<IncidentReportDraft> {
    const response = await apiClient.get<IncidentReportDraft>(`/events/${eventId}/incident-report`)
    return response.data
  },
}
