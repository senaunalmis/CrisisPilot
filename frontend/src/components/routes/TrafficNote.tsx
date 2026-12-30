import type { TrafficReport } from '@/entities/types'

const formatDate = (date: Date) =>
  date.toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' })

const formatDay = (day: string) => formatDate(new Date(`${day}T00:00:00`))

/** What the traffic figures mean and where they come from. The source asks to be named. */
export const TrafficNote = ({ traffic }: { traffic: TrafficReport }) => (
  <p className="text-[10px] text-on-surface-variant">
    {traffic.isOutdated && (
      <strong role="note" className="block font-normal text-[#d29922]">
        PortWatch does not answer at the moment. These are its last figures, received on{' '}
        {formatDate(new Date(traffic.receivedAt))}.
      </strong>
    )}
    Ships per day from {formatDay(traffic.from)} to {formatDay(traffic.to)}. Normal is the average from{' '}
    {formatDay(traffic.referenceFrom)} to {formatDay(traffic.referenceTo)}, before the Red Sea attacks. Drops of{' '}
    {-traffic.lowTrafficPercent}% or more are highlighted. Ships that switch their signal off are not counted. Low
    traffic does not prove that a passage is closed. Sources: Kpler; UN Global Platform;{' '}
    <a href="https://portwatch.imf.org" target="_blank" rel="noreferrer" className="text-primary hover:underline">
      IMF PortWatch (portwatch.imf.org)
    </a>
    . Averages calculated by CrisisPilot.
  </p>
)
