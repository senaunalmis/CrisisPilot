import { useEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import { Marker, type Map } from 'maplibre-gl'
import { Icon } from '@/shared/ui'

export interface MapShip {
  id: string
  name: string
  position: [number, number]
  hasAlert: boolean
}

interface ShipMarkerProps {
  map: Map
  ship: MapShip
  isSelected: boolean
  onSelect: () => void
}

/** The map library positions the element and React draws its content. */
export const ShipMarker = ({ map, ship, isSelected, onSelect }: ShipMarkerProps) => {
  const [element] = useState(() => document.createElement('div'))
  const [longitude, latitude] = ship.position
  const description = `${ship.name}, estimated position${ship.hasAlert ? ', alert' : ''}`

  useEffect(() => {
    const marker = new Marker({ element }).setLngLat([longitude, latitude]).addTo(map)
    return () => {
      marker.remove()
    }
  }, [map, element, longitude, latitude])

  return createPortal(
    <button
      onClick={onSelect}
      title={description}
      aria-label={description}
      aria-pressed={isSelected}
      className={`flex items-center justify-center w-7 h-7 rounded-full border-2 bg-[#0A0C10] ${
        ship.hasAlert ? 'text-[#F85149]' : 'text-white'
      } ${isSelected ? 'border-white' : 'border-outline-variant'}`}
    >
      <Icon name="directions_boat" className="text-[16px]" />
    </button>,
    element
  )
}
