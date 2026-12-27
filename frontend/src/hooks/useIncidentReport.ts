import { useQuery } from '@tanstack/react-query'
import { incidentReportService } from '@/services/incidentReportService'

export const useIncidentReport = (eventId: string) => {
  return useQuery({
    queryKey: ['incident-report', eventId],
    queryFn: () => incidentReportService.getDraft(eventId),
  })
}
