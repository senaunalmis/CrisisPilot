import apiClient from './apiClient'
import type { AssistantQuery, AssistantReply } from '@/entities/types'

// The AI model usually answers within seconds, but its queue can be long.
const SLOW_REQUEST = { timeout: 10 * 60 * 1000 }

export const assistantService = {
  async sendMessage(message: string, previous: AssistantQuery | null): Promise<AssistantReply> {
    const response = await apiClient.post<AssistantReply>('/assistant/messages', { message, previous }, SLOW_REQUEST)
    return response.data
  },

  /** Answers a completed query without the AI model. */
  async runQuery(query: AssistantQuery): Promise<AssistantReply> {
    const response = await apiClient.post<AssistantReply>('/assistant/queries', query)
    return response.data
  },
}
