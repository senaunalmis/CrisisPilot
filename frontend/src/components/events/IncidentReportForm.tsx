import { useState } from 'react'
import { formatIncidentReport } from '@/utils/formatIncidentReport'
import type { IncidentReportDraft } from '@/entities/types'

/** A person completes the draft and sends it. The entries stay in the browser. */
export const IncidentReportForm = ({ draft }: { draft: IncidentReportDraft }) => {
  const [changes, setChanges] = useState<Record<string, string>>({})
  const [copyResult, setCopyResult] = useState('')

  const fields = draft.fields.map((field) => ({ ...field, value: changes[field.key] ?? field.value }))
  const missing = fields.filter((field) => field.required && !field.value.trim())

  const handleChange = (key: string, value: string) => {
    setChanges((current) => ({ ...current, [key]: value }))
    setCopyResult('')
  }

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(formatIncidentReport(fields))
      setCopyResult('Report copied.')
    } catch {
      setCopyResult('The report could not be copied.')
    }
  }

  const inputClass =
    'w-full bg-surface-container-lowest border border-outline-variant rounded px-2 py-1 text-sm text-on-surface'

  return (
    <div className="space-y-3">
      {fields.map((field) => {
        const inputProps = {
          id: `report-${field.key}`,
          value: field.value,
          required: field.required,
          'aria-describedby': field.hint ? `report-${field.key}-hint` : undefined,
          className: inputClass,
        }

        return (
          <div key={field.key}>
            <label htmlFor={inputProps.id} className="block text-xs text-on-surface mb-1">
              {field.label}
              {field.required && <span className="text-error"> *</span>}
            </label>
            {field.multiline ? (
              <textarea {...inputProps} rows={5} onChange={(event) => handleChange(field.key, event.target.value)} />
            ) : (
              <input {...inputProps} onChange={(event) => handleChange(field.key, event.target.value)} />
            )}
            {field.hint && (
              <p id={inputProps['aria-describedby']} className="text-[11px] text-on-surface-variant mt-0.5">
                {field.hint}
              </p>
            )}
          </div>
        )
      })}

      <div className="border-t border-outline-variant pt-3 space-y-2">
        <p className={`text-xs ${missing.length > 0 ? 'text-[#d29922]' : 'text-on-surface-variant'}`}>
          {missing.length > 0
            ? `Still to be completed: ${missing.map((field) => field.label).join(', ')}.`
            : 'All required fields are filled in. Check them before you send the report.'}
        </p>
        <button
          onClick={handleCopy}
          className="bg-primary text-on-primary px-4 py-2 rounded font-label-caps font-bold hover:bg-primary/90"
        >
          Copy report
        </button>
        <p role="status" className="text-xs text-on-surface">
          {copyResult}
        </p>
      </div>
    </div>
  )
}
