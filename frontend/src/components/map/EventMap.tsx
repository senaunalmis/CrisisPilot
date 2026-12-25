import { useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { Map, Marker, NavigationControl, setWorkerUrl } from 'maplibre-gl'
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url'
import 'maplibre-gl/dist/maplibre-gl.css'
import type { Event, EventLocation } from '@/entities/types'
import { RouteLines, type MapRoute } from './RouteLines'
import { ShipMarker, type MapShip } from './ShipMarker'
import { MAP_STYLE_URL, customizeMapStyle } from './mapStyle'

setWorkerUrl(workerUrl)

const STATUS_STYLES: Record<Event['status'], { label: string; color: string }> = {
  critical: { label: 'Critical', color: '#F85149' },
  elevated: { label: 'High', color: '#d29922' },
  monitoring: { label: 'Medium', color: '#58a6ff' },
  stable: { label: 'Low', color: '#3fb950' },
}

const WORLD_BOUNDS: [number, number, number, number] = [-130, -45, 180, 75]
const FOCUS_ZOOM = 4
const STACK_SPACING_PX = 20

type LocatedEvent = Event & { location: EventLocation }

const hasLocation = (event: Event): event is LocatedEvent => Boolean(event.location)

export interface EventMapProps {
  events: Event[]
  selectedEvent?: Event | null
  onEventSelect: (event: Event) => void
  routes?: MapRoute[]
  ships?: MapShip[]
  selectedShipId?: string
  onShipSelect?: (id: string) => void
}

export const EventMap = ({
  events,
  selectedEvent,
  onEventSelect,
  routes,
  ships = [],
  selectedShipId,
  onShipSelect,
}: EventMapProps) => {
  const containerRef = useRef<HTMLDivElement>(null)
  const [map, setMap] = useState<Map | null>(null)
  const [isStyleReady, setIsStyleReady] = useState(false)
  const [notice, setNotice] = useState('Loading map...')

  useEffect(() => {
    if (!containerRef.current) return

    let created: Map
    try {
      created = new Map({
        container: containerRef.current,
        style: MAP_STYLE_URL,
        bounds: WORLD_BOUNDS,
        attributionControl: { compact: true },
      })
    } catch {
      setNotice('This browser cannot draw the map (WebGL is not available).')
      return
    }

    created.addControl(new NavigationControl({ showCompass: false }), 'bottom-right')
    created.on('style.load', () => {
      customizeMapStyle(created)
      setIsStyleReady(true)
    })
    created.on('load', () => setNotice(''))
    created.on('error', () => {
      if (!created.isStyleLoaded()) setNotice('The map background could not be loaded.')
    })
    setMap(created)

    return () => {
      setMap(null)
      setIsStyleReady(false)
      created.remove()
    }
  }, [])

  const location = selectedEvent?.location
  const longitude = location?.longitude
  const latitude = location?.latitude

  useEffect(() => {
    if (!map || longitude === undefined || latitude === undefined) return
    map.flyTo({ center: [longitude, latitude], zoom: Math.max(map.getZoom(), FOCUS_ZOOM) })
  }, [map, longitude, latitude])

  const locatedEvents = events.filter(hasLocation)
  const missingCount = events.length - locatedEvents.length

  // Events at the same point are drawn side by side so that each can be clicked.
  const stackSizes: Record<string, number> = {}

  return (
    <div className="relative w-full h-full bg-[#0b1626]">
      <div ref={containerRef} className="w-full h-full" />

      {map && isStyleReady && routes && <RouteLines map={map} routes={routes} />}

      {map &&
        locatedEvents.map((event) => {
          const point = `${event.location.longitude},${event.location.latitude}`
          const stackIndex = stackSizes[point] ?? 0
          stackSizes[point] = stackIndex + 1

          return (
            <EventMarker
              key={event.id}
              map={map}
              event={event}
              offset={stackIndex * STACK_SPACING_PX}
              isSelected={event.id === selectedEvent?.id}
              onSelect={() => onEventSelect(event)}
            />
          )
        })}

      {map &&
        ships.map((ship) => (
          <ShipMarker
            key={ship.id}
            map={map}
            ship={ship}
            isSelected={ship.id === selectedShipId}
            onSelect={() => onShipSelect?.(ship.id)}
          />
        ))}

      <div className="absolute bottom-2 left-2 bg-surface-container/90 border border-outline-variant rounded px-2 py-1 text-[10px] text-on-surface-variant pointer-events-none">
        <div className="flex gap-3">
          {Object.values(STATUS_STYLES).map(({ label, color }) => (
            <span key={label} className="flex items-center gap-1">
              <span className="w-2 h-2 rounded-full" style={{ backgroundColor: color }} />
              {label}
            </span>
          ))}
        </div>
        <p className="mt-1">
          Locations are approximate.
          {missingCount > 0 && ` Not on the map (no location): ${missingCount}`}
        </p>
      </div>

      {notice && (
        <p role="status" className="absolute top-14 left-2 right-2 text-center text-sm text-on-surface-variant pointer-events-none">
          {notice}
        </p>
      )}
    </div>
  )
}

interface EventMarkerProps {
  map: Map
  event: LocatedEvent
  offset: number
  isSelected: boolean
  onSelect: () => void
}

/** The map library positions the element and React draws its content. */
const EventMarker = ({ map, event, offset, isSelected, onSelect }: EventMarkerProps) => {
  const [element] = useState(() => document.createElement('div'))
  const { longitude, latitude, name } = event.location
  const { color, label } = STATUS_STYLES[event.status]
  const description = `${event.zoneName} (${name}, ${label})`

  useEffect(() => {
    const marker = new Marker({ element, offset: [offset, 0] }).setLngLat([longitude, latitude]).addTo(map)
    return () => {
      marker.remove()
    }
  }, [map, element, longitude, latitude, offset])

  return createPortal(
    <button
      onClick={onSelect}
      title={description}
      aria-label={description}
      aria-pressed={isSelected}
      className="relative flex items-center justify-center w-5 h-5"
    >
      <span className="absolute inset-0 rounded-full border-2 map-pulse" style={{ borderColor: color }} />
      <span
        className={`w-3.5 h-3.5 rounded-full border-2 transition-transform hover:scale-125 ${
          isSelected ? 'scale-125 border-white' : 'border-[#0A0C10]'
        }`}
        style={{ backgroundColor: color }}
      />
    </button>,
    element
  )
}
