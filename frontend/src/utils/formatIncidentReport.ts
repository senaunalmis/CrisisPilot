import type { ReportField } from '@/entities/types'

const MISSING = '[TO BE COMPLETED]'

/** The report as plain text. Missing required fields stay visible, empty optional ones are left out. */
export const formatIncidentReport = (fields: ReportField[]) =>
  ['INCIDENT REPORT (DRAFT)', ...fields
    .filter((field) => field.required || field.value.trim())
    .map((field) => `${field.label}: ${field.value.trim() || MISSING}`)].join('\n')
