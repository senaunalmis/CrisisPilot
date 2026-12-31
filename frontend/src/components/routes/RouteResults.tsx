import type { RoutePlan, SeaRoute } from '@/entities/types'
import { Icon } from '@/shared/ui'

export interface RouteOption {
  label: string
  route: SeaRoute
  color: string
  isClosed: boolean
}

const ALTERNATIVE_COLORS = ['#58a6ff', '#bc8cff', '#39c5cf']

export const getRouteOptions = ({ usual, isUsualOpen, alternatives }: RoutePlan): RouteOption[] => [
  {
    label: isUsualOpen ? 'Usual route (open)' : 'Usual route (closed)',
    route: usual,
    color: isUsualOpen ? '#3fb950' : '#F85149',
    isClosed: !isUsualOpen,
  },
  ...alternatives.map((route, index) => ({
    label: `Alternative ${index + 1}${index === 0 ? ' (shortest)' : ''}`,
    route,
    color: ALTERNATIVE_COLORS[index % ALTERNATIVE_COLORS.length],
    isClosed: false,
  })),
]

interface RouteResultsProps {
  options: RouteOption[]
  selectedIndex: number
  isTooLargeForPanama: boolean
  onSelect: (index: number) => void
}

export const RouteResults = ({ options, selectedIndex, isTooLargeForPanama, onSelect }: RouteResultsProps) => (
  <div className="p-density-med space-y-2">
    {options.length === 1 && options[0].isClosed && (
      <p role="alert" className="text-sm text-[#d29922]">
        There is no other sea route between these ports. Choose a port outside the closed area, or plan land or air
        transport.
      </p>
    )}
    {options.map(({ label, route, color }, index) => (
      <button
        key={label}
        onClick={() => onSelect(index)}
        aria-pressed={index === selectedIndex}
        className={`w-full text-left p-density-med rounded bg-surface-container border ${
          index === selectedIndex ? 'border-primary' : 'border-outline-variant'
        }`}
      >
        <span className="flex items-center gap-2 text-sm font-bold text-on-surface">
          <span className="w-3 h-1 rounded" style={{ backgroundColor: color }} />
          {label}
        </span>
        <span className="block text-sm text-on-surface mt-1">
          {route.distanceNm.toLocaleString()} nm, {route.days} days
          {route.extraNm > 0 && (
            <span className="text-[#d29922]">
              {' '}
              (+{route.extraNm.toLocaleString()} nm, +{route.extraDays} days)
            </span>
          )}
        </span>
        {route.passages.length > 0 && (
          <span className="block text-[11px] text-on-surface-variant mt-1">Via: {route.passages.join(', ')}</span>
        )}
        {typeof route.eventDistanceKm === 'number' && (
          <span className="flex items-center gap-1 text-[11px] text-[#F85149] font-bold mt-1">
            <Icon name="warning" className="text-[14px]" />
            Warning: passes about {route.eventDistanceKm} km from the event
          </span>
        )}
      </button>
    ))}
    <p className="text-[11px] text-on-surface-variant">
      {isTooLargeForPanama
        ? 'No route uses the Panama Canal, because the ship is too large for it. '
        : 'The size of the ship is not checked. '}
      Sailing time only. Port time, canal queues, weather, and security are not included. For planning, not for
      navigation.
    </p>
  </div>
)
