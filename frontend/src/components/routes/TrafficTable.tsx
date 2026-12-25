import { useId } from 'react'
import { useTraffic } from '@/hooks/useRoutePlanning'
import type { Passage } from '@/entities/types'
import { TrafficNote } from './TrafficNote'

interface TrafficTableProps {
  passages: Passage[]
  /** With both, each passage gets a checkbox that marks it as closed. */
  closedPassages?: string[]
  onToggle?: (id: string) => void
}

const formatChange = (percent: number | null | undefined) =>
  percent == null ? '–' : `${percent > 0 ? '+' : percent < 0 ? '−' : ''}${Math.abs(percent)}%`

/** The passages with the ship traffic observed in each. It informs the person and marks nothing as closed. */
export const TrafficTable = ({ passages, closedPassages, onToggle }: TrafficTableProps) => {
  const traffic = useTraffic()
  const id = useId()

  return (
    <div className="space-y-1">
      <table className="w-full text-xs text-on-surface">
        <thead>
          <tr className="text-[10px] text-on-surface-variant">
            <th scope="col" className="text-left font-normal">
              Passage
            </th>
            <th scope="col" className="text-right font-normal">
              Ships/day
            </th>
            <th scope="col" className="text-right font-normal">
              vs normal
            </th>
            <th scope="col" className="text-right font-normal">
              vs year ago
            </th>
          </tr>
        </thead>
        <tbody>
          {passages.map((passage) => {
            const observed = traffic.data?.passages[passage.id]
            return (
              <tr key={passage.id}>
                <th scope="row" className="text-left font-normal py-0.5">
                  {onToggle ? (
                    <label htmlFor={`${id}-${passage.id}`} className="flex items-center gap-1.5">
                      <input
                        id={`${id}-${passage.id}`}
                        type="checkbox"
                        checked={closedPassages?.includes(passage.id) ?? false}
                        onChange={() => onToggle(passage.id)}
                      />
                      {passage.name}
                    </label>
                  ) : (
                    passage.name
                  )}
                </th>
                {observed ? (
                  <>
                    <td className="text-right tabular-nums">{Math.round(observed.shipsPerDay)}</td>
                    <td className={`text-right tabular-nums ${observed.isLow ? 'text-[#d29922] font-bold' : ''}`}>
                      {formatChange(observed.changePercent)}
                    </td>
                    <td className="text-right tabular-nums">{formatChange(observed.yearAgoChangePercent)}</td>
                  </>
                ) : (
                  <td colSpan={3} className="text-right text-on-surface-variant">
                    {traffic.isLoading ? '…' : 'no data'}
                  </td>
                )}
              </tr>
            )
          })}
        </tbody>
      </table>
      {traffic.data && <TrafficNote traffic={traffic.data} />}
      {traffic.isError && !traffic.data && (
        <p className="text-[10px] text-[#d29922]">The ship traffic could not be loaded. Routes still work.</p>
      )}
    </div>
  )
}
