import { useState, type FormEvent } from 'react'
import { useSignIn } from '@/hooks/useSession'
import { getRefusal } from '@/services/getRefusal'
import { Button, Card } from '@/shared/ui'

const INPUT_CLASS =
  'w-full bg-surface-container-lowest border border-outline-variant rounded px-2 py-1.5 text-sm text-on-surface'

export const SignIn = () => {
  const signIn = useSignIn()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault()
    if (!signIn.isPending) signIn.mutate({ username, password }, { onError: () => setPassword('') })
  }

  return (
    <Card className="w-full max-w-sm p-6">
      <form onSubmit={handleSubmit} className="space-y-3">
        <h1 className="text-headline-md font-headline-md font-bold tracking-tighter text-primary">CrisisPilot</h1>
        <label className="block space-y-1 text-xs text-on-surface-variant">
          <span>Username</span>
          <input
            value={username}
            onChange={(event) => setUsername(event.target.value)}
            autoComplete="username"
            autoCapitalize="none"
            autoFocus
            required
            maxLength={100}
            className={INPUT_CLASS}
          />
        </label>
        <label className="block space-y-1 text-xs text-on-surface-variant">
          <span>Password</span>
          <input
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            autoComplete="current-password"
            required
            maxLength={200}
            className={INPUT_CLASS}
          />
        </label>
        <Button type="submit" disabled={signIn.isPending} className="w-full disabled:opacity-50">
          {signIn.isPending ? 'Signing in...' : 'Sign in'}
        </Button>
        {signIn.isError && (
          <p role="alert" className="text-sm text-[#d29922]">
            {getRefusal(signIn.error, 'Signing in did not work. Is the backend running?')}
          </p>
        )}
        <p className="text-[11px] text-on-surface-variant">
          Accounts are created on the computer that runs CrisisPilot, with scripts/add_user.py.
        </p>
      </form>
    </Card>
  )
}
