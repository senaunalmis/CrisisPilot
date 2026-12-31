import { Link } from 'react-router-dom'
import type { RouteAnswer, RouteSummary } from '@/entities/types'
import { IgnoredClosures } from './IgnoredClosures'

const formatPort = ({ name, country }: RouteAnswer['origin']) => `${name}, ${country}`

const buildPlannerLink = ({ origin, destination, closedPassages, speedKnots }: RouteAnswer) =>
  `/routes?${new URLSearchParams({
    from: origin.code,
    to: destination.code,
    closed: closedPassages.map((passage) => passage.id).join(','),
    speed: String(speedKnots),
  })}`

export const RouteReply = ({ answer }: { answer: RouteAnswer }) => {
  const { closedPassages, isUsualOpen, alternatives } = answer

  return (
    <div className="space-y-2">
      <p>
        Understood: {formatPort(answer.origin)} → {formatPort(answer.destination)}, {answer.speedKnots} knots
        {answer.isSpeedAssumed && ' (assumed)'},{' '}
        {closedPassages.length > 0
          ? `closed: ${closedPassages.map((passage) => passage.name).join(', ')}`
          : 'no passage closed'}
        .
      </p>
      <IgnoredClosures places={answer.otherClosures} />
      <ul className="space-y-2">
        <RouteItem
          label={isUsualOpen ? 'Usual route' : 'Usual route (closed)'}
          route={answer.usual}
          eventDistanceKm={answer.eventDistanceKm}
        />
        {alternatives.map((route, index) => (
          <RouteItem
            key={route.passages.join()}
            label={`Alternative ${index + 1}`}
            route={route}
            eventDistanceKm={answer.eventDistanceKm}
          />
        ))}
      </ul>
      {!isUsualOpen && alternatives.length === 0 && (
        <p className="text-[#d29922]">
          No other sea route is left. Choose another port, or plan land or air transport.
        </p>
      )}
      <p className="text-[11px] text-on-surface-variant">
        Sailing time only, without port time, canal queues, ship size or weather. For planning, not for navigation.
      </p>
      <Link to={buildPlannerLink(answer)} className="inline-block text-primary hover:underline">
        Show on the map in the Route Planner
      </Link>
    </div>
  )
}

interface RouteItemProps {
  label: string
  route: RouteSummary
  eventDistanceKm: number
}

const RouteItem = ({ label, route, eventDistanceKm }: RouteItemProps) => (
  <li className="p-2 rounded border border-outline-variant">
    <span className="font-bold">{label}:</span> {route.distanceNm.toLocaleString()} nm, {route.days} days
    {route.extraNm > 0 && (
      <span className="text-[#d29922]">
        {' '}
        (+{route.extraNm.toLocaleString()} nm, +{route.extraDays} days)
      </span>
    )}
    {route.passages.length > 0 && (
      <span className="block text-xs text-on-surface-variant">Via: {route.passages.join(', ')}</span>
    )}
    {route.events.length > 0 && (
      <span className="block text-xs text-[#F85149] mt-1">
        Analyzed events within {eventDistanceKm} km:{' '}
        {route.events.map((event, index) => (
          <span key={event.eventId}>
            {index > 0 && '; '}
            <Link to={`/events?event=${event.eventId}`} className="underline">
              {event.title}
            </Link>
          </span>
        ))}
      </span>
    )}
  </li>
)
