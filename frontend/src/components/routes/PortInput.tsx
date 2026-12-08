import type { Port } from '@/entities/types'

export const PORT_LIST_ID = 'ports'

export const formatPort = (port: Port) => `${port.name}, ${port.country} (${port.code})`

interface PortInputProps {
  label: string
  value: string
  onChange: (value: string) => void
}

/** Text field with suggestions from the <PortList> on the same page. */
export const PortInput = ({ label, value, onChange }: PortInputProps) => (
  <label className="block text-[11px] text-on-surface-variant">
    {label}
    <input
      list={PORT_LIST_ID}
      value={value}
      onChange={(event) => onChange(event.target.value)}
      placeholder="Type a port name"
      className="mt-1 w-full bg-surface-container-lowest border border-outline-variant rounded px-2 py-1.5 text-sm text-on-surface"
    />
  </label>
)

export const PortList = ({ ports }: { ports: Port[] }) => (
  <datalist id={PORT_LIST_ID}>
    {ports.map((port) => (
      <option key={port.code} value={formatPort(port)} />
    ))}
  </datalist>
)
