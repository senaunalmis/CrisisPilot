import { useEffect, useState } from 'react'
import { useSearch } from '@/context/SearchContext'
import { eventService } from '@/services/eventService'

const TYPING_PAUSE_MS = 500

interface EventSearchHandlers {
  onResults: () => void
  onError: () => void
}

/** The texts of the events that match the search box, or null when nothing is searched. The handlers must be stable. */
export const useEventSearch = ({ onResults, onError }: EventSearchHandlers) => {
  const { search } = useSearch()
  const [matchingTexts, setMatchingTexts] = useState<Set<string> | null>(null)
  const query = search.trim()

  useEffect(() => {
    // An answer that arrives after the next letter was typed must not replace the newer one.
    let isCurrent = true

    const runSearch = async () => {
      if (!query) {
        setMatchingTexts(null)
        return
      }
      try {
        const texts = await eventService.searchEvents(query)
        if (!isCurrent) return
        setMatchingTexts(new Set(texts))
        onResults()
      } catch {
        if (!isCurrent) return
        setMatchingTexts(null)
        onError()
      }
    }

    const timeout = setTimeout(runSearch, TYPING_PAUSE_MS)
    return () => {
      isCurrent = false
      clearTimeout(timeout)
    }
  }, [query, onResults, onError])

  return { query, matchingTexts }
}
