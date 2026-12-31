import { useEffect, type FormEvent } from 'react'
import { Button, Icon } from '@/shared/ui'
import { useLocation, useNavigate } from 'react-router-dom'
import { useSearch } from '@/context/SearchContext'
import { useSignOut, useUserName } from '@/hooks/useSession'

export const TopAppBar = () => {
  const { search, setSearch } = useSearch()
  const userName = useUserName()
  const signOut = useSignOut()
  const { pathname } = useLocation()
  const navigate = useNavigate()

  // The search filters the analyzed events, which are listed on the Events page.
  const isOnEvents = pathname === '/events'

  useEffect(() => {
    if (!isOnEvents) setSearch('')
  }, [pathname, isOnEvents, setSearch])

  // On another page, only Enter or a click opens the list, not the first letter.
  const handleSubmit = (event: FormEvent) => {
    event.preventDefault()
    if (search.trim() && !isOnEvents) navigate('/events')
  }

  return (
    <nav className="bg-surface-container-lowest border-b border-outline-variant flex justify-between items-center w-full px-gutter h-14 z-50 shrink-0">
      <div className="flex-1 flex items-center">
        <span className="text-headline-md font-headline-md font-bold tracking-tighter text-primary">
          CrisisPilot
        </span>
      </div>
      <div className="flex items-center gap-density-med">
        <form
          role="search"
          onSubmit={handleSubmit}
          className="relative flex items-center gap-unit border border-outline-variant focus-within:border-primary px-2 py-1 rounded bg-surface-container-low text-label-caps font-label-caps text-on-surface-variant"
        >
          <Icon name="search" className="text-[14px]" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="bg-transparent border-none text-on-surface outline-none focus:ring-0 p-0 text-[11px] w-48 placeholder-outline"
            aria-label="Search analyzed events"
            placeholder="Search analyzed events..."
            type="text"
          />
          <button
            type="button"
            onClick={() => setSearch('')}
            aria-label="Clear the search"
            className={`flex hover:text-on-surface ${search ? '' : 'invisible'}`}
          >
            <Icon name="close" className="text-[14px]" />
          </button>
          {search.trim() && !isOnEvents && (
            <button
              type="submit"
              className="absolute left-0 right-0 top-full mt-1 px-3 py-2 rounded border border-outline-variant bg-surface-container text-left text-xs text-on-surface hover:bg-surface-variant"
            >
              Show the matching events (Enter)
            </button>
          )}
        </form>
      </div>
      <div className="flex-1 min-w-0 flex items-center justify-end gap-3 text-xs">
        <span className="truncate text-on-surface-variant" title={userName}>
          {userName}
        </span>
        <Button
          variant="outline"
          size="sm"
          onClick={() => signOut.mutate()}
          disabled={signOut.isPending}
          className="shrink-0"
        >
          {signOut.isError ? 'Try to sign out again' : 'Sign out'}
        </Button>
      </div>
    </nav>
  )
}
