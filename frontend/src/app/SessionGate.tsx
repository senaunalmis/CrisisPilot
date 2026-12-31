import type { ReactNode } from 'react'
import { useSession } from '@/hooks/useSession'
import { SignIn } from '@/pages/SignIn'
import { ErrorState, LoadingState } from '@/shared/ui'

/** Shows the application only to a person who is signed in. The backend refuses everybody else too. */
export const SessionGate = ({ children }: { children: ReactNode }) => {
  const session = useSession()

  if (session.data) return children
  return (
    <div className="bg-surface-container-lowest text-on-surface min-h-screen grid place-items-center p-gutter">
      {session.isLoading ? (
        <LoadingState />
      ) : session.data === null ? (
        <SignIn />
      ) : (
        <ErrorState message="The backend does not answer. Is it running?" onRetry={() => session.refetch()} />
      )}
    </div>
  )
}
