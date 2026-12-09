import type { Event } from '@/entities/types'
import { ClaimLine } from './ClaimLine'

const RISK_COLORS = { Low: 'text-[#3fb950]', Medium: 'text-[#d29922]', High: 'text-error' }

interface CoursesOfActionProps {
  event: Event
}

/** Key facts and the courses of action, each statement with its sources. */
export const CoursesOfAction = ({ event }: CoursesOfActionProps) => {
  const analysis = event.analysis
  const courses = analysis?.courses_of_action ?? []
  if (courses.length === 0) return null

  const precedents = analysis?.precedents ?? []
  const grounding = analysis?.grounding
  const claimProps = { precedents, reportUrl: event.sourceUrl }

  return (
    <div className="space-y-3">
      {grounding && grounding.claims > 0 && (
        <p className="text-[11px] text-on-surface-variant">
          {grounding.supported} of {grounding.claims} statements cite a source
          {grounding.assumption > 0 && `, ${grounding.assumption} are assumptions`}
          {grounding.invalid > 0 && `, ${grounding.invalid} cite a source the system did not give`}.
          {precedents.length === 0 && ' No past events were found as evidence.'}
        </p>
      )}

      {(analysis?.key_facts ?? []).length > 0 && (
        <div>
          <div className="text-[10px] font-label-caps text-on-surface-variant mb-1">KEY FACTS</div>
          <ul className="space-y-1.5">
            {analysis?.key_facts?.map((claim) => (
              <ClaimLine key={claim.statement} claim={claim} {...claimProps} />
            ))}
          </ul>
        </div>
      )}

      <div>
        <div className="text-[10px] font-label-caps text-on-surface-variant mb-1">COURSES OF ACTION</div>
        <div className="space-y-2">
          {courses.map((course, index) => {
            const isRecommended = analysis?.recommended_course === index + 1

            return (
              <section
                key={course.name}
                className={`p-2 rounded border ${isRecommended ? 'border-primary' : 'border-outline-variant'}`}
              >
                <div className="flex justify-between gap-2">
                  <h4 className="text-sm font-bold text-on-surface">
                    {index + 1}. {course.name}
                  </h4>
                  <span className={`text-[10px] font-label-caps whitespace-nowrap ${RISK_COLORS[course.risk]}`}>
                    {course.risk.toUpperCase()} RISK
                  </span>
                </div>
                {isRecommended && (
                  <p className="text-[10px] text-primary">
                    AI recommendation, the decision is yours. {analysis?.recommendation_reason}
                  </p>
                )}
                <p className="text-xs text-on-surface-variant mt-1">{course.description}</p>
                <div className="grid grid-cols-2 gap-2 mt-1 text-xs">
                  <ul>
                    {course.advantages.map((item) => (
                      <li key={item} className="text-[#3fb950]">+ {item}</li>
                    ))}
                  </ul>
                  <ul>
                    {course.disadvantages.map((item) => (
                      <li key={item} className="text-[#F85149]">− {item}</li>
                    ))}
                  </ul>
                </div>
                {course.claims.length > 0 && (
                  <ul className="mt-1 space-y-1.5 border-t border-outline-variant pt-1">
                    {course.claims.map((claim) => (
                      <ClaimLine key={claim.statement} claim={claim} {...claimProps} />
                    ))}
                  </ul>
                )}
              </section>
            )
          })}
        </div>
      </div>
    </div>
  )
}
