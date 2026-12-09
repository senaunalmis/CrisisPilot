import { useState, type FormEvent } from 'react'
import { useRecordDecision } from '@/hooks/useDecisions'
import type { CourseOfAction } from '@/entities/types'

const OTHER = 'other'
const NAME_KEY = 'crisispilot.decidedBy'

interface DecisionFormProps {
  eventId: string
  courses: CourseOfAction[]
  recommendedCourse?: number
}

/** The person chooses a course of action, or describes another one, and says why. */
export const DecisionForm = ({ eventId, courses, recommendedCourse }: DecisionFormProps) => {
  const record = useRecordDecision(eventId)
  const [choice, setChoice] = useState('')
  const [otherAction, setOtherAction] = useState('')
  const [reason, setReason] = useState('')
  const [name, setName] = useState(() => localStorage.getItem(NAME_KEY) ?? '')

  const isOther = choice === OTHER
  const isReady =
    choice !== '' && reason.trim() !== '' && name.trim() !== '' && (!isOther || otherAction.trim() !== '')

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault()
    if (!isReady) return
    localStorage.setItem(NAME_KEY, name.trim())
    record.mutate(
      {
        course: isOther ? null : Number(choice),
        ...(isOther && { other_action: otherAction.trim() }),
        reason: reason.trim(),
        decided_by: name.trim(),
      },
      {
        onSuccess: () => {
          setChoice('')
          setOtherAction('')
          setReason('')
        },
      }
    )
  }

  const inputClass =
    'w-full bg-surface-container-lowest border border-outline-variant rounded px-2 py-1 text-sm text-on-surface'

  return (
    <form onSubmit={handleSubmit} className="space-y-2 border-t border-outline-variant pt-3">
      <div className="text-[10px] font-label-caps text-on-surface-variant">YOUR DECISION</div>
      <fieldset className="space-y-1">
        <legend className="sr-only">Course of action</legend>
        {courses.map((course, index) => (
          <label key={course.name} className="flex items-center gap-2 text-sm text-on-surface">
            <input
              type="radio"
              name="course"
              value={index + 1}
              checked={choice === String(index + 1)}
              onChange={(event) => setChoice(event.target.value)}
            />
            {index + 1}. {course.name}
            {recommendedCourse === index + 1 && <span className="text-[10px] text-primary">(AI recommendation)</span>}
          </label>
        ))}
        <label className="flex items-center gap-2 text-sm text-on-surface">
          <input type="radio" name="course" value={OTHER} checked={isOther} onChange={() => setChoice(OTHER)} />
          None of these: another action
        </label>
      </fieldset>
      {isOther && (
        <textarea
          value={otherAction}
          onChange={(event) => setOtherAction(event.target.value)}
          placeholder="Describe the action"
          rows={2}
          maxLength={2000}
          className={inputClass}
        />
      )}
      <textarea
        value={reason}
        onChange={(event) => setReason(event.target.value)}
        placeholder="Reason for the decision"
        rows={2}
        maxLength={2000}
        className={inputClass}
      />
      <input
        value={name}
        onChange={(event) => setName(event.target.value)}
        placeholder="Your name and role"
        maxLength={100}
        className={inputClass}
      />
      <button
        type="submit"
        disabled={!isReady || record.isPending}
        className="w-full bg-primary text-on-primary py-2 rounded font-label-caps font-bold hover:bg-primary/90 disabled:opacity-50"
      >
        {record.isPending ? 'Recording...' : 'Record decision'}
      </button>
      <p className="text-[11px] text-on-surface-variant">
        Decisions are added to the log and cannot be changed. A new decision replaces the current one, and the earlier
        one stays in the log.
      </p>
      {record.isError && (
        <p role="alert" className="text-sm text-[#d29922]">
          The decision could not be recorded.
        </p>
      )}
    </form>
  )
}
