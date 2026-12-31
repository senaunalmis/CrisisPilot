import type { Event } from '@/entities/types'
import apiClient from './apiClient'
import { toEvent, type BackendEvent } from './toEvent'

export const eventService = {
  async getEvents(): Promise<Event[]> {
    const response = await apiClient.get<{ events: BackendEvent[] }>('/events')
    return response.data.events.map(toEvent)
  },

  async getEventById(id: string): Promise<Event> {
    const response = await apiClient.get<BackendEvent>(`/events/${id}`)
    return toEvent(response.data)
  },

  /** The full texts of the events that match */
  async searchEvents(query: string): Promise<string[]> {
    const response = await apiClient.get<{ results: { event_text: string }[] }>('/events/search', {
      params: { q: query },
    })
    return response.data.results.map((result) => result.event_text)
  },
}
