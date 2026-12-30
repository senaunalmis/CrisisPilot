import { Icon } from '@/shared/ui'
import { useLocation, useNavigate } from 'react-router-dom'
import { useSearch } from '@/context/SearchContext'
import { useSignOut, useUserName } from '@/hooks/useSession'

export const TopAppBar = () => {
  const { search, setSearch } = useSearch()
  const userName = useUserName()
  const signOut = useSignOut()
  const location = useLocation()
  const navigate = useNavigate()

  // The search filters the analyzed events, which are listed on the Events page.
  const handleSearch = (value: string) => {
    setSearch(value)
    if (value && location.pathname !== '/events') navigate('/events')
  }
  return (
    <nav className="bg-surface-container-lowest border-b border-outline-variant flex justify-between items-center w-full px-gutter h-14 z-50 shrink-0">
      <div className="flex-1 flex items-center">
        <span className="text-headline-md font-headline-md font-bold tracking-tighter text-primary">
          CrisisPilot
        </span>
      </div>
      <div className="flex items-center gap-density-med">
        <div className="flex items-center gap-unit border border-outline-variant px-2 py-1 rounded bg-surface-container-low text-label-caps font-label-caps text-on-surface-variant">
          <Icon name="search" className="text-[14px]" />
          <input
            value={search}
            onChange={(e) => handleSearch(e.target.value)}
            className="bg-transparent border-none text-on-surface focus:ring-0 p-0 text-[11px] w-48 placeholder-outline"
            placeholder="Search analyzed events..."
            type="text"
          />
        </div>
      </div>
      <div className="flex-1 min-w-0 flex items-center justify-end gap-3 text-xs">
        <span className="truncate text-on-surface-variant" title={userName}>
          {userName}
        </span>
        <button
          onClick={() => signOut.mutate()}
          disabled={signOut.isPending}
          className="shrink-0 text-primary hover:underline disabled:opacity-50"
        >
          {signOut.isError ? 'Try to sign out again' : 'Sign out'}
        </button>
      </div>
    </nav>
  )
}
