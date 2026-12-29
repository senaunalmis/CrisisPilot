import { useQuery } from '@tanstack/react-query'
import { impactService } from '@/services/impactService'

/** Not kept, because the tracked shipments change. The routes are kept by the backend. */
export const useImpact = (closedPassages: string[]) => {
  const closed = [...closedPassages].sort()
  return useQuery({
    queryKey: ['impact', closed],
    queryFn: () => impactService.getImpact(closed),
    enabled: closed.length > 0,
    staleTime: 0,
  })
}
