import type { Port } from '@/entities/types'

export const formatPort = (port: Port) => `${port.name}, ${port.country} (${port.code})`

/**
 * The port that a person typed: a suggestion, "Rotterdam (NLRTM)", "nlrtm", or
 * "Rotterdam". A name that several ports have is not enough.
 */
export const findPort = (ports: Port[], text: string): Port | undefined => {
  const typed = text.trim().toLowerCase()
  const exact = ports.find((port) =>
    [formatPort(port), `${port.name} (${port.code})`, port.code].some((form) => form.toLowerCase() === typed)
  )
  if (exact) return exact
  const sameName = ports.filter((port) => port.name.toLowerCase() === typed)
  return sameName.length === 1 ? sameName[0] : undefined
}
