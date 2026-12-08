import { LazyEventMap } from '@/components/map/LazyEventMap'
import type { EventMapProps } from '@/components/map/EventMap'

export const WorldMap = (props: EventMapProps) => (
  <div className="flex-1 min-w-0">
    <LazyEventMap {...props} />
  </div>
)
