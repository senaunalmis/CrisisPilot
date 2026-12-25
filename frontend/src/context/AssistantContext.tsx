import { createContext, useState, type ReactNode } from 'react'
import { useMutation } from '@tanstack/react-query'
import { assistantService } from '@/services/assistantService'
import type { AssistantQuery, AssistantReply, Port } from '@/entities/types'

export interface AssistantTurn {
  id: number
  message: string
  /** Missing while the answer is on its way, null when it failed */
  reply?: AssistantReply | null
}

interface AssistantContextValue {
  turns: AssistantTurn[]
  /** The latest answer that arrived. Its ports can still be chosen. */
  lastReply: AssistantReply | null
  isAnswering: boolean
  ask: (message: string) => void
  /** Continues the last answer, which asked for one of several ports. */
  choosePort: (port: Port) => void
  clear: () => void
}

export const AssistantContext = createContext<AssistantContextValue | null>(null)

/**
 * Keeps the conversation while the person visits other pages. It is not
 * stored: reloading the page clears it.
 */
export const AssistantProvider = ({ children }: { children: ReactNode }) => {
  const [turns, setTurns] = useState<AssistantTurn[]>([])
  const request = useMutation({ mutationFn: (send: () => Promise<AssistantReply>) => send() })

  const lastReply = [...turns].reverse().find((turn) => turn.reply)?.reply ?? null

  const add = async (message: string, send: () => Promise<AssistantReply>) => {
    if (request.isPending) return
    const id = Date.now()
    setTurns((current) => [...current, { id, message }])
    const reply = await request.mutateAsync(send).catch(() => null)
    setTurns((current) => current.map((turn) => (turn.id === id ? { ...turn, reply } : turn)))
  }

  const ask = (message: string) => {
    const previous = lastReply?.query ?? null
    void add(message, () => assistantService.sendMessage(message, previous))
  }

  const choosePort = (port: Port) => {
    if (lastReply?.answer.type !== 'choosePort') return
    const query: AssistantQuery = {
      ...lastReply.query,
      [lastReply.answer.field]: { name: port.name, country: port.country, code: port.code },
    }
    void add(`${port.name}, ${port.country}`, () => assistantService.runQuery(query))
  }

  return (
    <AssistantContext.Provider
      value={{ turns, lastReply, isAnswering: request.isPending, ask, choosePort, clear: () => setTurns([]) }}
    >
      {children}
    </AssistantContext.Provider>
  )
}
