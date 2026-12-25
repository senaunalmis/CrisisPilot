import type { Impact } from '@/entities/types'
import { formatDays } from '@/utils/formatDays'

/** What an arrival means for the destination, in one line for each date that is known. */
export const ImpactLines = ({ impact }: { impact: Impact }) => {
  const { arrivesAt, delayDays, daysAfterNeed, daysAfterStock } = impact

  return (
    <ul className="text-xs text-on-surface">
      <li>
        Arrives about {new Date(arrivesAt).toLocaleDateString()}
        {delayDays !== 0 && `, ${formatDays(delayDays)} ${delayDays > 0 ? 'later' : 'earlier'} than first planned`}
      </li>
      {daysAfterNeed !== null && (
        <li className={daysAfterNeed > 0 ? 'text-[#F85149] font-bold' : ''}>
          {daysAfterNeed > 0 ? `${formatDays(daysAfterNeed)} too late` : `In time, ${formatDays(daysAfterNeed)} to spare`}
        </li>
      )}
      {daysAfterStock !== null && (
        <li className={daysAfterStock > 0 ? 'text-[#F85149] font-bold' : ''}>
          {daysAfterStock > 0
            ? `No stock for ${formatDays(daysAfterStock)}`
            : `Stock lasts ${formatDays(daysAfterStock)} longer`}
        </li>
      )}
    </ul>
  )
}
