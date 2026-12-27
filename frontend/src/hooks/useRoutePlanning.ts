import { useMutation, useQuery } from '@tanstack/react-query'
import { eventService } from '@/services/eventService'
import { routeService } from '@/services/routeService'
import type { RoutePlanRequest } from '@/entities/types'

export const useRouteOptions = () => {
  return useQuery({
    queryKey: ['route-options'],
    queryFn: () => routeService.getOptions(),
    staleTime: Infinity,
  })
}

/** Observed ship traffic through the passages. The source is updated once a week. */
export const useTraffic = () => {
  return useQuery({
    queryKey: ['passage-traffic'],
    queryFn: () => routeService.getTraffic(),
    staleTime: 60 * 60 * 1000,
  })
}

/** The event that led to the planning, and the passages that it may close. */
export const useRouteEvent = (eventId: string | null) => {
  return useQuery({
    queryKey: ['route-event', eventId],
    queryFn: async () => {
      const id = eventId ?? ''
      const [event, affectedPassages] = await Promise.all([
        eventService.getEventById(id),
        routeService.getAffectedPassages(id),
      ])
      return { event, affectedPassages }
    },
    enabled: eventId !== null,
  })
}

export const useRoutePlan = (eventId: string | null) => {
  return useMutation({
    mutationFn: (request: RoutePlanRequest) => routeService.planRoutes(request, eventId),
  })
}
