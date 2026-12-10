import { useMutation, useMutationState, useQuery, useQueryClient } from '@tanstack/react-query'
import { signalService } from '@/services/signalService'

const SIGNALS_KEY = ['signals']
const ANALYZE_KEY = ['analyze-signal']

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
    mutationKey: ANALYZE_KEY,
    mutationFn: (id: string) => signalService.analyzeSignal(id),
    onSuccess: () =>
      Promise.all(
        [SIGNALS_KEY, ['events'], ['dashboard-metrics'], ['latest-critical-event']].map((queryKey) =>
          queryClient.invalidateQueries({ queryKey })
        )
      ),
  })
}

/**
 * Ids of the signals being analyzed. Kept by the query client rather than by
 * a component, so that it survives leaving the tab while the analysis runs.
 */
export const useAnalyzingSignalIds = () =>
  useMutationState({
    filters: { mutationKey: ANALYZE_KEY, status: 'pending' },
    select: (mutation) => mutation.state.variables as string,
  })

/** Ids of the signals whose last analysis failed, also while the tab was closed. */
export const useFailedSignalIds = () =>
  useMutationState({
    filters: { mutationKey: ANALYZE_KEY, status: 'error' },
    select: (mutation) => mutation.state.variables as string,
  })
