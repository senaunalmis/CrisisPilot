import type { Event } from '@/entities/types'
import { CoursesOfAction } from './CoursesOfAction'

interface ResponseOptionsProps {
  event: Event
}

/** The three courses of action, or the single strategy of analyses made before them. */
export const ResponseOptions = ({ event }: ResponseOptionsProps) => {
  if (event.analysis?.courses_of_action?.length) return <CoursesOfAction event={event} />

  const strategy = event.analysis?.recommended_strategy
  return (
    <div>
      <div className="text-[10px] font-label-caps text-on-surface-variant mb-1">RECOMMENDED STRATEGY</div>
      <p className="text-on-surface">{strategy?.name || event.primaryThreatVector}</p>
      {strategy?.reason && <p className="text-on-surface-variant text-xs mt-1">{strategy.reason}</p>}
    </div>
  )
}
