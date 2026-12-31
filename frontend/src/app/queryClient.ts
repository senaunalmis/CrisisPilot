import { MutationCache, QueryCache, QueryClient } from '@tanstack/react-query'
import { isAxiosError } from 'axios'
import { SESSION_KEY, sessionChannel } from '@/hooks/useSession'

const isSignedOut = (error: unknown) => isAxiosError(error) && error.response?.status === 401

/** The session can end while the page is open. The sign in page then takes its place. */
const handleError = (error: unknown) => {
  if (isSignedOut(error)) queryClient.setQueryData(SESSION_KEY, null)
}

export const queryClient: QueryClient = new QueryClient({
  queryCache: new QueryCache({ onError: handleError }),
  mutationCache: new MutationCache({ onError: handleError }),
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: (failureCount, error) => failureCount < 1 && !isSignedOut(error),
      staleTime: 5 * 60 * 1000, // 5 minutes
    },
  },
})

// Without this, a form would name one person while the backend records another.
sessionChannel.onmessage = () => queryClient.invalidateQueries({ queryKey: SESSION_KEY })
