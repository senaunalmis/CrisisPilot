import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { signalService } from '@/services/signalService'

const SIGNALS_KEY = ['signals']

export const useSignals = () => {
  return useQuery({
    queryKey: SIGNALS_KEY,
    queryFn: () => signalService.getSignals(),
    refetchInterval: 60 * 1000,
  })
}

export const useRefreshSignals = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: () => signalService.refreshSignals(),
    onSuccess: (data) => queryClient.setQueryData(SIGNALS_KEY, data),
  })
}

export const useAnalyzeSignal = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (id: string) => signalService.analyzeSignal(id),
    onSuccess: () =>
      Promise.all(
        [SIGNALS_KEY, ['events'], ['dashboard-metrics'], ['latest-critical-event']].map((queryKey) =>
          queryClient.invalidateQueries({ queryKey })
        )
      ),
  })
}
