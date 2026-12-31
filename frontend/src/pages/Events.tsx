import { useState, useEffect, useCallback } from 'react'
import { useSearchParams } from 'react-router-dom'
import { useEvents } from '@/hooks/useEvents'
import { useSelectedEvent } from '@/hooks/useSelectedEvent'
import { LoadingState, ErrorState } from '@/shared/ui'
import { Toast } from '@/shared/ui/Toast'
import { EventFeed } from '@/components/events/EventFeed'
import { SignalFeed } from '@/components/events/SignalFeed'
import { WorldMap } from '@/components/events/WorldMap'
import { IntelligencePanel } from '@/components/events/IntelligencePanel'
import { GenerateResponseModal } from '@/components/events/GenerateResponseModal'
import { ImpactTimeline } from '@/components/events/ImpactTimeline'
import { NetworkNodes } from '@/components/events/NetworkNodes'
import { generateBriefing } from '@/utils/generateBriefing'
import { useSearch } from '@/context/SearchContext'
import { eventService } from '@/services/eventService'

const FEED_TABS = [
  { id: 'news', label: 'Incoming News' },
  { id: 'events', label: 'Analyzed' },
] as const

type FeedTab = (typeof FEED_TABS)[number]['id']

export const Events = () => {
  const { data, isLoading, error } = useEvents()
  const { selectedEvent, setSelectedEvent } = useSelectedEvent()
  const { search } = useSearch()
  const [feedTab, setFeedTab] = useState<FeedTab>('news')
  const [isModalOpen, setIsModalOpen] = useState(false)
  const [toastMessage, setToastMessage] = useState('')
  const [showToast, setShowToast] = useState(false)
  const [matchingTexts, setMatchingTexts] = useState<Set<string> | null>(null)
  
  const handleEventOpen = useCallback(async (eventId: string) => {
    try {
      setSelectedEvent(await eventService.getEventById(eventId))
    } catch {
      setToastMessage('The analysis could not be opened.')
      setShowToast(true)
    }
  }, [setSelectedEvent])

  // The dashboard map links to /events?event=<id>
  const [searchParams] = useSearchParams()
  const linkedEventId = searchParams.get('event')

  useEffect(() => {
    if (linkedEventId) handleEventOpen(linkedEventId)
  }, [linkedEventId, handleEventOpen])

  useEffect(() => {
    // An answer that arrives after the next letter was typed must not replace the newer one.
    let isCurrent = true
    const searchEvents = async () => {
      if (!search.trim()) {
        setMatchingTexts(null)
        return
      }

      try {
        const results = await eventService.searchEvents(search)
        if (!isCurrent) return

        setMatchingTexts(new Set(results.map((result) => result.event_text)))
        setFeedTab('events')
      } catch (err) {
        console.error(err)
        if (!isCurrent) return
        setMatchingTexts(null)
        setToastMessage('Search failed. Showing all events.')
        setShowToast(true)
      }
    }

    const timeout = setTimeout(searchEvents, 500)

    return () => {
      isCurrent = false
      clearTimeout(timeout)
    }
  }, [search])

  if (isLoading) return <LoadingState />
  if (error) return <ErrorState message="Failed to load events" />

  const allEvents = data?.events || []
  const events = matchingTexts
    ? allEvents.filter((event) => matchingTexts.has(event.description ?? ''))
    : allEvents

  const handleShare = () => {
    if (!selectedEvent) return
    const briefing = generateBriefing(selectedEvent)
    navigator.clipboard.writeText(briefing)
    setToastMessage('Brief copied to clipboard')
    setShowToast(true)
  }

  
  return (
    <main className="flex-1 flex flex-col relative overflow-hidden bg-surface-container-lowest">
      <div className="flex-1 flex overflow-hidden">
        <div className="w-80 border-r border-outline-variant bg-surface flex flex-col flex-shrink-0 z-10">
          <div className="flex border-b border-outline-variant bg-surface-container">
            {FEED_TABS.map((tab) => (
              <button
                key={tab.id}
                onClick={() => setFeedTab(tab.id)}
                aria-pressed={feedTab === tab.id}
                className={`flex-1 p-density-med text-label-caps font-label-caps border-b-2 ${
                  feedTab === tab.id ? 'border-primary text-on-surface' : 'border-transparent text-on-surface-variant'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>
          {feedTab === 'news' ? (
            <SignalFeed onEventOpen={handleEventOpen} />
          ) : (
            <EventFeed
              events={events}
              emptyMessage={
                matchingTexts && allEvents.length > 0
                  ? `No analyzed event matches "${search.trim()}".`
                  : 'No analyzed events.'
              }
              selectedEvent={selectedEvent}
              onEventSelect={setSelectedEvent}
            />
          )}
        </div>
        <WorldMap
          events={events}
          selectedEvent={selectedEvent}
          onEventSelect={setSelectedEvent}
        />
        <IntelligencePanel
          selectedEvent={selectedEvent}
          onEventClose={() => setSelectedEvent(null)}
          onDecide={() => setIsModalOpen(true)}
          onShare={handleShare}
        />
        <GenerateResponseModal
          isOpen={isModalOpen}
          onClose={() => setIsModalOpen(false)}
          selectedEvent={selectedEvent}
        />
        <Toast message={toastMessage} isVisible={showToast} onClose={() => setShowToast(false)} />
      </div>

      <div className="h-48 border-t border-outline-variant bg-surface-container-lowest flex flex-shrink-0 z-20">
        <ImpactTimeline selectedEvent={selectedEvent} />
        <NetworkNodes selectedEvent={selectedEvent} />
      </div>
    </main>
  )
}
