import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { decisionService } from '@/services/decisionService'
import type { DecisionRequest } from '@/entities/types'

const eventKey = (eventId: string) => ['decisions', eventId]

export const useEventDecisions = (eventId: string | undefined) => {
  return useQuery({
    queryKey: eventKey(eventId ?? ''),
    queryFn: () => decisionService.forEvent(eventId ?? ''),
    enabled: eventId !== undefined,
  })
}

export const useDecisionLog = () => {
  return useQuery({
    queryKey: ['decisions'],
    queryFn: () => decisionService.log(),
  })
}

export const useRecordDecision = (eventId: string) => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (request: DecisionRequest) => decisionService.record(eventId, request),
    // Refreshes this event's decisions and the whole log.
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['decisions'] }),
  })
}
