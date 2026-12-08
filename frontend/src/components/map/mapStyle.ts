import type { Map } from 'maplibre-gl'

/** Free OpenStreetMap vector tiles. No API key is needed. */
export const MAP_STYLE_URL = 'https://tiles.openfreemap.org/styles/dark'

const LAYER_COLORS = [
  ['background', 'background-color', '#222b37'],
  ['water', 'fill-color', '#0b1626'],
  ['landcover_glacier', 'fill-color', '#2d3846'],
  ['landcover_ice_shelf', 'fill-color', '#2d3846'],
  ['boundary_country_z0-4', 'line-color', '#465364'],
  ['boundary_country_z5-', 'line-color', '#465364'],
  ['water_name', 'text-color', '#6f9bd1'],
  ['water_name', 'text-halo-color', '#0b1626'],
  ['place_country_major', 'text-color', '#a9b4c2'],
  ['place_country_minor', 'text-color', '#a9b4c2'],
  ['place_country_other', 'text-color', '#a9b4c2'],
  ['place_city_large', 'text-color', '#8b97a6'],
  ['place_city', 'text-color', '#8b97a6'],
] as const

const LABELED_SOURCE_LAYERS = ['place', 'water_name']

/** Separates land from sea (the original is almost black) and shows names in English only. */
export const customizeMapStyle = (map: Map) => {
  for (const [layer, property, color] of LAYER_COLORS) {
    if (map.getLayer(layer)) map.setPaintProperty(layer, property, color)
  }

  for (const layer of map.getStyle().layers) {
    if (layer.type === 'symbol' && LABELED_SOURCE_LAYERS.includes(layer['source-layer'] ?? '')) {
      map.setLayoutProperty(layer.id, 'text-field', ['coalesce', ['get', 'name:en'], ['get', 'name_en'], ['get', 'name']])
    }
  }
}
