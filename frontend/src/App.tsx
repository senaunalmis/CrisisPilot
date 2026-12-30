import { QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter } from 'react-router-dom'
import { AppRouter } from './app/AppRouter'
import { queryClient } from './app/queryClient'
import { SessionGate } from './app/SessionGate'
import { AssistantProvider } from '@/context/AssistantContext'
import { SearchProvider } from '@/context/SearchContext'

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <SessionGate>
        <SearchProvider>
          <AssistantProvider>
            <BrowserRouter>
              <AppRouter />
            </BrowserRouter>
          </AssistantProvider>
        </SearchProvider>
      </SessionGate>
    </QueryClientProvider>
  )
}

export default App
