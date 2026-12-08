import { Suspense, lazy } from 'react'
import type { EventMapProps } from './EventMap'

// The map library is large, so it is loaded only by pages that show a map.
const EventMap = lazy(() => import('./EventMap').then((module) => ({ default: module.EventMap })))

export const LazyEventMap = (props: EventMapProps) => (
  <Suspense
    fallback={
      <div className="w-full h-full flex items-center justify-center text-sm text-on-surface-variant">Loading map...</div>
    }
  >
    <EventMap {...props} />
  </Suspense>
)
