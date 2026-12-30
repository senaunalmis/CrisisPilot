import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { authService } from '@/services/authService'

export const SESSION_KEY = ['session']

/** All tabs share one session, so the others must hear when the person changes. */
export const sessionChannel = new BroadcastChannel('crisispilot.session')
const tellOtherTabs = () => sessionChannel.postMessage('changed')

/** The person who is signed in, or null */
export const useSession = () => {
  return useQuery({
    queryKey: SESSION_KEY,
    queryFn: () => authService.getUser(),
    staleTime: Infinity,
  })
}

/** The name that the backend records with a decision */
export const useUserName = () => useSession().data?.name ?? ''

export const useSignIn = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: authService.signIn,
    onSuccess: (user) => {
      // Nothing that an earlier person loaded stays on the screen.
      queryClient.removeQueries({ predicate: ({ queryKey }) => queryKey[0] !== SESSION_KEY[0] })
      queryClient.setQueryData(SESSION_KEY, user)
      tellOtherTabs()
    },
  })
}

export const useSignOut = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: authService.signOut,
    onSuccess: () => {
      queryClient.setQueryData(SESSION_KEY, null)
      tellOtherTabs()
    },
  })
}
