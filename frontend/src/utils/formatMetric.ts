const UNKNOWN_LABEL = 'Unknown'

interface MetricFormat {
  prefix?: string
  suffix?: string
  digits?: number
}

/** Formats a value that may be missing. A missing value is never shown as 0. */
export const formatMetric = (
  value: number | null | undefined,
  { prefix = '', suffix = '', digits }: MetricFormat = {}
): string => {
  if (value === null || value === undefined) return UNKNOWN_LABEL
  return `${prefix}${digits === undefined ? value : value.toFixed(digits)}${suffix}`
}
