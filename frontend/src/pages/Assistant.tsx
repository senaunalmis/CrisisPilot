import { useEffect, useRef, useState, type FormEvent } from 'react'
import { ReplyView } from '@/components/assistant/ReplyView'
import { useAssistant } from '@/hooks/useAssistant'

const EXAMPLES = [
  'From Mersin to Singapore with the Suez Canal closed',
  'Gemilerimde alarm var mı?',
  'Which events have the highest risk?',
]
const MAX_MESSAGE_LENGTH = 1000

export const Assistant = () => {
  const { turns, lastReply, isAnswering, ask, choosePort, clear } = useAssistant()
  const [message, setMessage] = useState('')
  const endRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    endRef.current?.scrollIntoView({ block: 'end' })
  }, [turns])

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault()
    if (!message.trim() || isAnswering) return
    ask(message.trim())
    setMessage('')
  }

  return (
    <main className="flex-1 flex flex-col overflow-hidden bg-surface-container-lowest">
      <div className="p-density-med border-b border-outline-variant bg-surface-container flex justify-between gap-4">
        <div>
          <h1 className="text-label-caps font-label-caps text-on-surface">Assistant</h1>
          <p className="text-[11px] text-on-surface-variant mt-1">
            The AI only reads your message. Routes and figures are calculated. The assistant changes nothing. Messages
            go to the AI service, so do not write confidential information.
          </p>
        </div>
        {turns.length > 0 && !isAnswering && (
          <button onClick={clear} className="shrink-0 text-xs text-on-surface-variant hover:text-on-surface">
            Clear
          </button>
        )}
      </div>

      <div className="flex-1 overflow-y-auto p-gutter" aria-live="polite">
        <div className="max-w-3xl mx-auto space-y-4 text-sm text-on-surface">
          {turns.length === 0 && (
            <div className="space-y-2">
              <p className="text-on-surface-variant">Ask in English or Turkish, for example:</p>
              {EXAMPLES.map((example) => (
                <button
                  key={example}
                  onClick={() => ask(example)}
                  className="block text-left px-3 py-2 rounded border border-outline-variant hover:border-primary"
                >
                  {example}
                </button>
              ))}
            </div>
          )}
          {turns.map((turn) => (
            <div key={turn.id} className="space-y-2">
              <p className="ml-auto w-fit max-w-[80%] px-3 py-2 rounded bg-primary-container text-on-primary-container whitespace-pre-wrap break-words">
                {turn.message}
              </p>
              <div className="max-w-[90%] px-3 py-2 rounded bg-surface-container border border-outline-variant">
                {turn.reply === undefined && <p className="text-on-surface-variant">Working on it...</p>}
                {turn.reply === null && (
                  <p role="alert" className="text-[#d29922]">
                    No answer was received. The AI service may be busy. Try again.
                  </p>
                )}
                {turn.reply && (
                  <ReplyView
                    answer={turn.reply.answer}
                    onChoosePort={turn.reply === lastReply && !isAnswering ? choosePort : undefined}
                  />
                )}
              </div>
            </div>
          ))}
          <div ref={endRef} />
        </div>
      </div>

      <form onSubmit={handleSubmit} className="p-density-med border-t border-outline-variant bg-surface">
        <div className="max-w-3xl mx-auto flex gap-2">
          <input
            value={message}
            onChange={(event) => setMessage(event.target.value)}
            maxLength={MAX_MESSAGE_LENGTH}
            aria-label="Message"
            placeholder="From which port to which port? What is closed?"
            className="flex-1 bg-surface-container-lowest border border-outline-variant rounded px-3 py-2 text-sm text-on-surface"
          />
          <button
            type="submit"
            disabled={!message.trim() || isAnswering}
            className="px-4 bg-primary text-on-primary rounded font-label-caps font-bold hover:bg-primary/90 disabled:opacity-50"
          >
            Send
          </button>
        </div>
      </form>
    </main>
  )
}
