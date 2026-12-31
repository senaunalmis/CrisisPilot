import { useEffect } from 'react'
import { Button, Icon } from '@/shared/ui'
import { useLocation } from 'react-router-dom'
import { useSearch } from '@/context/SearchContext'
import { useSignOut, useUserName } from '@/hooks/useSession'

export const TopAppBar = () => {
  const { search, setSearch } = useSearch()
  const userName = useUserName()
  const signOut = useSignOut()
  const { pathname } = useLocation()

  // The search filters the list of the Events page, so it is only shown there.
  const isOnEvents = pathname === '/events'

  useEffect(() => {
    if (!isOnEvents) setSearch('')
  }, [isOnEvents, setSearch])

  return (
    <nav className="bg-surface-container-lowest border-b border-outline-variant flex justify-between items-center w-full px-gutter h-14 z-50 shrink-0">
      <div className="flex-1 flex items-center">
        <span className="text-headline-md font-headline-md font-bold tracking-tighter text-primary">
          CrisisPilot
        </span>
      </div>
      <div className="flex items-center gap-density-med">
        {isOnEvents && (
          <div
            role="search"
            className="flex items-center gap-unit border border-outline-variant focus-within:border-primary px-2 py-1 rounded bg-surface-container-low text-label-caps font-label-caps text-on-surface-variant"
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
          </div>
        )}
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
