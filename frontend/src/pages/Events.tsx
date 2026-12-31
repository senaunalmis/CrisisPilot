import { useCallback, useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { DecisionModal } from '@/components/events/DecisionModal'
import { EventFeed } from '@/components/events/EventFeed'
import { ImpactTimeline } from '@/components/events/ImpactTimeline'
import { IntelligencePanel } from '@/components/events/IntelligencePanel'
import { NetworkNodes } from '@/components/events/NetworkNodes'
import { SignalFeed } from '@/components/events/SignalFeed'
import { WorldMap } from '@/components/events/WorldMap'
import type { Event } from '@/entities/types'
import { useEvents } from '@/hooks/useEvents'
import { useEventSearch } from '@/hooks/useEventSearch'
import { eventService } from '@/services/eventService'
import { ErrorState, LoadingState } from '@/shared/ui'
import { Toast } from '@/shared/ui/Toast'
import { generateBriefing } from '@/utils/generateBriefing'

const FEED_TABS = [
  { id: 'news', label: 'Incoming News' },
  { id: 'events', label: 'Analyzed' },
] as const

type FeedTab = (typeof FEED_TABS)[number]['id']

export const Events = () => {
  const { data: allEvents = [], isLoading, error } = useEvents()
  const [selectedEvent, setSelectedEvent] = useState<Event | null>(null)
  const [feedTab, setFeedTab] = useState<FeedTab>('news')
  const [isModalOpen, setIsModalOpen] = useState(false)
  const [toastMessage, setToastMessage] = useState('')
  const closeToast = useCallback(() => setToastMessage(''), [])

  const showMatches = useCallback(() => setFeedTab('events'), [])
  const reportFailedSearch = useCallback(() => setToastMessage('Search failed. Showing all events.'), [])
  const { query, matchingTexts } = useEventSearch({ onResults: showMatches, onError: reportFailedSearch })

  const openEvent = useCallback(async (eventId: string) => {
    try {
      setSelectedEvent(await eventService.getEventById(eventId))
    } catch {
      setToastMessage('The analysis could not be opened.')
    }
  }, [])

  // Other pages link to /events?event=<id>
  const [searchParams] = useSearchParams()
  const linkedEventId = searchParams.get('event')
  useEffect(() => {
    if (linkedEventId) openEvent(linkedEventId)
  }, [linkedEventId, openEvent])

  if (isLoading) return <LoadingState />
  if (error) return <ErrorState message="Failed to load events" />

  const events = matchingTexts
    ? allEvents.filter((event) => matchingTexts.has(event.description ?? ''))
    : allEvents

  const copyBriefing = async () => {
    if (!selectedEvent) return
    try {
      await navigator.clipboard.writeText(generateBriefing(selectedEvent))
      setToastMessage('Brief copied to clipboard')
    } catch {
      setToastMessage('The brief could not be copied.')
    }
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
            <SignalFeed onEventOpen={openEvent} />
          ) : (
            <EventFeed
              events={events}
              emptyMessage={
                matchingTexts && allEvents.length > 0
                  ? `No analyzed event matches "${query}".`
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
          onShare={copyBriefing}
        />
        <DecisionModal
          isOpen={isModalOpen}
          onClose={() => setIsModalOpen(false)}
          selectedEvent={selectedEvent}
        />
        <Toast message={toastMessage} isVisible={toastMessage !== ''} onClose={closeToast} />
      </div>

      <div className="h-48 border-t border-outline-variant bg-surface-container-lowest flex flex-shrink-0 z-20">
        <ImpactTimeline selectedEvent={selectedEvent} />
        <NetworkNodes selectedEvent={selectedEvent} />
      </div>
    </main>
  )
}
