import { useState, type KeyboardEvent } from 'react'
import type { Port } from '@/entities/types'

export const PORT_LIST_ID = 'ports'

export const formatPort = (port: Port) => `${port.name}, ${port.country} (${port.code})`

interface PortInputProps {
  label: string
  value: string
  onChange: (value: string) => void
}

/**
 * Text field with suggestions from the <PortList> on the same page.
 *
 * Browsers only suggest the ports that match the text in the field, so a
 * chosen port would hide all the others. The field is therefore emptied on
 * focus, with the chosen port as a hint. Escape, or leaving the field
 * without choosing, brings the port back; an arrow key brings it back for
 * editing.
 */
export const PortInput = ({ label, value, onChange }: PortInputProps) => {
  const [previous, setPrevious] = useState<string | null>(null)

  const handleFocus = () => {
    if (!value) return
    setPrevious(value)
    onChange('')
  }

  const restore = () => {
    if (previous) onChange(previous)
  }

  const handleKeyDown = (event: KeyboardEvent<HTMLInputElement>) => {
    const wantsToEdit = event.key === 'ArrowLeft' || event.key === 'ArrowRight'
    if (!value && previous && (event.key === 'Escape' || wantsToEdit)) restore()
  }

  const handleBlur = () => {
    if (!value && previous) onChange(previous)
    setPrevious(null)
  }

  return (
    <label className="block text-[11px] text-on-surface-variant">
      {label}
      <input
        list={PORT_LIST_ID}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        onFocus={handleFocus}
        onBlur={handleBlur}
        onKeyDown={handleKeyDown}
        placeholder={previous ?? 'Type a port name'}
        className="mt-1 w-full bg-surface-container-lowest border border-outline-variant rounded px-2 py-1.5 text-sm text-on-surface"
      />
    </label>
  )
}

export const PortList = ({ ports }: { ports: Port[] }) => (
  <datalist id={PORT_LIST_ID}>
    {ports.map((port) => (
      <option key={port.code} value={formatPort(port)} />
    ))}
  </datalist>
)
