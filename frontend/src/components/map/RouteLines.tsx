import { useEffect } from 'react'
import { LngLatBounds, type GeoJSONSource, type Map } from 'maplibre-gl'

export interface MapRoute {
  coordinates: [number, number][]
  color: string
  isDashed?: boolean
  isSelected?: boolean
}

const SOURCE_ID = 'sea-routes'
const LINE_WIDTH = { selected: 4, other: 2 }

interface RouteLinesProps {
  map: Map
  routes: MapRoute[]
}

/** Draws sea routes. Render it only after the map style has loaded. The selected route is thicker, and the map moves to it. */
export const RouteLines = ({ map, routes }: RouteLinesProps) => {
  useEffect(() => {
    const data = {
      type: 'FeatureCollection' as const,
      features: [...routes]
        .sort((a, b) => Number(a.isSelected ?? false) - Number(b.isSelected ?? false))
        .map(({ coordinates, color, isDashed = false, isSelected = false }) => ({
          type: 'Feature' as const,
          properties: {
            color,
            isDashed,
            width: isSelected ? LINE_WIDTH.selected : LINE_WIDTH.other,
          },
          geometry: { type: 'LineString' as const, coordinates },
        })),
    }

    const source = map.getSource<GeoJSONSource>(SOURCE_ID)
    if (source) {
      source.setData(data)
      return
    }

    map.addSource(SOURCE_ID, { type: 'geojson', data })
    for (const isDashed of [false, true]) {
      map.addLayer({
        id: `${SOURCE_ID}-${isDashed ? 'dashed' : 'solid'}`,
        type: 'line',
        source: SOURCE_ID,
        filter: ['==', ['get', 'isDashed'], isDashed],
        layout: { 'line-cap': 'round', 'line-join': 'round' },
        paint: {
          'line-color': ['get', 'color'],
          'line-width': ['get', 'width'],
          ...(isDashed && { 'line-dasharray': [1, 2] }),
        },
      })
    }
  }, [map, routes])

  const selected = routes.find((route) => route.isSelected)?.coordinates

  useEffect(() => {
    if (!selected) return
    const bounds = new LngLatBounds()
    selected.forEach((point) => bounds.extend(point))
    map.fitBounds(bounds, { padding: 50 })
  }, [map, selected])

  return null
}
