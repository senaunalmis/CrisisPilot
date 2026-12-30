import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { scenarioService } from '@/services/scenarioService'

const SCENARIOS_KEY = ['scenarios']

export const useScenarios = () => {
  return useQuery({
    queryKey: SCENARIOS_KEY,
    queryFn: () => scenarioService.list(),
  })
}

/** A saved scenario never changes. */
export const useScenario = (id: string) => {
  return useQuery({
    queryKey: ['scenario', id],
    queryFn: () => scenarioService.open(id),
    staleTime: Infinity,
  })
}

export const useSaveScenario = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: scenarioService.save,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: SCENARIOS_KEY }),
  })
}
