export interface ReportField {
  key: string
  label: string
  required: boolean
  value: string
  hint: string | null
  multiline: boolean
}

/** A draft in the order of the online form of the NATO Shipping Centre. */
export interface IncidentReportDraft {
  event_title: string
  form_url: string
  fields: ReportField[]
}
