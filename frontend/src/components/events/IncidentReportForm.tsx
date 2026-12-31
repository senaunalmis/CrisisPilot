import { useState } from 'react'
import { Button, Icon } from '@/shared/ui'
import { formatIncidentReport } from '@/utils/formatIncidentReport'
import { getReportFormat, isWrongFormat } from '@/utils/reportFormats'
import type { ReportField } from '@/entities/types'
import { IncidentReportPrint } from './IncidentReportPrint'

interface IncidentReportFormProps {
  fields: ReportField[]
  onChange: (key: string, value: string) => void
}

/** The browser proposes the title of the page as the name of the PDF. */
const printReport = () => {
  const pageTitle = document.title
  document.title = `Incident report draft ${new Date().toISOString().slice(0, 10)}`
  window.print()
  document.title = pageTitle
}

/** A person completes the draft and sends it. The entries stay in the browser. */
export const IncidentReportForm = ({ fields, onChange }: IncidentReportFormProps) => {
  const [copyResult, setCopyResult] = useState('')

  const missing = fields.filter((field) => field.required && !field.value.trim())
  const wrong = fields.filter((field) => isWrongFormat(field.key, field.value))

  const handleChange = (key: string, text: string) => {
    onChange(key, getReportFormat(key)?.apply(text) ?? text)
    setCopyResult('')
  }

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(formatIncidentReport(fields))
      setCopyResult('Copied as text. You can paste it into an email or a document.')
    } catch {
      setCopyResult('The report could not be copied.')
    }
  }

  const inputClass =
    'w-full bg-surface-container-lowest border border-outline-variant rounded px-2 py-1 text-sm text-on-surface'

  return (
    <div className="space-y-3">
      {fields.map((field) => {
        const format = getReportFormat(field.key)
        const isWrong = isWrongFormat(field.key, field.value)
        const inputProps = {
          id: `report-${field.key}`,
          value: field.value,
          required: field.required,
          placeholder: format?.placeholder,
          'aria-invalid': isWrong,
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
              <input
                {...inputProps}
                inputMode={format && 'numeric'}
                onChange={(event) => handleChange(field.key, event.target.value)}
              />
            )}
            {/* Not while the person is still typing; the list below the form names it then. */}
            {isWrong && field.value.length === format?.placeholder.length && (
              <p className="text-[11px] text-[#d29922] mt-0.5">
                This is not possible. Use the format {format.placeholder}.
              </p>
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
        {wrong.length > 0 && (
          <p className="text-xs text-[#d29922]">Check the format of: {wrong.map((field) => field.label).join(', ')}.</p>
        )}
        <div className="flex flex-wrap gap-2">
          <Button onClick={printReport}>
            <Icon name="picture_as_pdf" className="text-lg leading-none" />
            Save as PDF
          </Button>
          <Button variant="outline" onClick={handleCopy}>
            <Icon name="content_copy" className="text-lg leading-none" />
            Copy as text
          </Button>
        </div>
        <p className="text-[11px] text-on-surface-variant">
          The print window opens. Choose &quot;Save as PDF&quot; there as the printer.
        </p>
        <p role="status" className="text-xs text-on-surface">
          {copyResult}
        </p>
      </div>
      <IncidentReportPrint fields={fields} />
    </div>
  )
}
