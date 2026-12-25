import { Link } from 'react-router-dom'
import type { AssistantAnswer, EventsAnswer, Port, ShipmentsAnswer } from '@/entities/types'
import { RouteReply } from './RouteReply'

interface ReplyViewProps {
  answer: AssistantAnswer
  /** Missing for earlier answers, whose ports can no longer be chosen */
  onChoosePort?: (port: Port) => void
}

export const ReplyView = ({ answer, onChoosePort }: ReplyViewProps) => {
  switch (answer.type) {
    case 'route':
      return <RouteReply answer={answer} />
    case 'choosePort':
      if (answer.choices.length === 0) {
        return (
          <p>
            I do not know a seaport called &quot;{answer.name}&quot; ({answer.field}). Try another name or a port
            nearby.
          </p>
        )
      }
      return (
        <div className="space-y-2">
          <p>
            Which port do you mean by &quot;{answer.name}&quot; ({answer.field})?
          </p>
          <div className="flex flex-wrap gap-2">
            {answer.choices.map((port) => (
              <button
                key={port.code}
                onClick={() => onChoosePort?.(port)}
                disabled={!onChoosePort}
                className="px-2 py-1 rounded border border-primary text-primary text-xs disabled:opacity-50"
              >
                {port.name}, {port.country} ({port.code})
              </button>
            ))}
          </div>
        </div>
      )
    case 'missingPorts':
      return (
        <p>
          {answer.missing.length === 2
            ? 'From which port to which port?'
            : answer.missing[0] === 'origin'
              ? 'From which port does the ship leave?'
              : 'Which port is the destination?'}
        </p>
      )
    case 'shipments':
      return <ShipmentsReply answer={answer} />
    case 'events':
      return <EventsReply answer={answer} />
    case 'problem':
      return <p>{answer.message}</p>
    case 'help':
      return (
        <p>
          I can calculate sea routes, list your tracked shipments with their alerts, and list the analyzed events with
          the highest risk. I cannot answer other questions.
        </p>
      )
  }
}

const ShipmentsReply = ({ answer }: { answer: ShipmentsAnswer }) => {
  if (answer.shipments.length === 0) return <p>No shipments are tracked.</p>

  return (
    <ul className="space-y-2">
      {answer.shipments.map((shipment) => (
        <li key={shipment.id} className="p-2 rounded border border-outline-variant">
          <Link to={`/shipments?shipment=${shipment.id}`} className="font-bold hover:underline">
            {shipment.name}
          </Link>
          <span className="block text-xs text-on-surface-variant">
            {shipment.origin} → {shipment.destination},{' '}
            {shipment.status === 'arrived'
              ? 'arrived (estimated)'
              : `arrives about ${new Date(shipment.arrivesAt).toLocaleDateString()} (estimated)`}
          </span>
          <span className={`block text-xs ${shipment.openAlerts.length > 0 ? 'text-[#F85149]' : 'text-on-surface-variant'}`}>
            {shipment.openAlerts.length > 0 ? `To review: ${shipment.openAlerts.join('; ')}` : 'No alerts to review'}
          </span>
        </li>
      ))}
    </ul>
  )
}

const EventsReply = ({ answer }: { answer: EventsAnswer }) => {
  if (answer.events.length === 0) return <p>No events were analyzed in the last {answer.maxAgeDays} days.</p>

  return (
    <div className="space-y-2">
      <p>
        {answer.events.length} of {answer.total} events analyzed in the last {answer.maxAgeDays} days, highest risk
        first:
      </p>
      <ul className="space-y-1">
        {answer.events.map((event) => (
          <li key={event.id}>
            <Link to={`/events?event=${event.id}`} className="hover:underline">
              {event.title}
            </Link>
            <span className="block text-xs text-on-surface-variant">
              {[event.locationName, event.crisisLevel, event.riskScore !== null && `risk ${event.riskScore}/100`]
                .filter(Boolean)
                .join(' · ')}
            </span>
          </li>
        ))}
      </ul>
    </div>
  )
}
