import type { ReportField } from '@/entities/types'

const MISSING = '[TO BE COMPLETED]'

export const REPORT_TITLE = 'INCIDENT REPORT (DRAFT)'

/** Missing required fields stay visible, empty optional ones are left out. */
export const getReportLines = (fields: ReportField[]) =>
  fields
    .filter((field) => field.required || field.value.trim())
    .map((field) => ({ key: field.key, label: field.label, value: field.value.trim() || MISSING }))

/** The report as plain text. */
export const formatIncidentReport = (fields: ReportField[]) =>
  [REPORT_TITLE, ...getReportLines(fields).map(({ label, value }) => `${label}: ${value}`)].join('\n')
