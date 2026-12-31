interface ReportFormat {
  placeholder: string
  /** Puts the separators in while the person types. */
  apply: (text: string) => string
  isValid: (text: string) => boolean
}

const groupDigits = (text: string, sizes: number[], separator: string) => {
  // "9:" means 09, so a single digit before a typed separator gets its zero.
  const digits = text.replace(/(^|\D)(\d)\D$/, '$10$2').replace(/\D/g, '')
  const groups: string[] = []
  let start = 0
  for (const size of sizes) {
    if (start < digits.length) groups.push(digits.slice(start, start + size))
    start += size
  }
  return groups.join(separator)
}

const isRealDate = (text: string) => {
  const date = new Date(`${text}T00:00:00Z`)
  // 31 February would otherwise count as a day in March.
  return /^\d{4}-\d{2}-\d{2}$/.test(text) && !Number.isNaN(date.getTime()) && date.toISOString().startsWith(text)
}

const REPORT_FORMATS: Record<string, ReportFormat | undefined> = {
  date: {
    placeholder: 'YYYY-MM-DD',
    apply: (text) => groupDigits(text, [4, 2, 2], '-'),
    isValid: isRealDate,
  },
  time: {
    placeholder: 'HH:MM',
    apply: (text) => groupDigits(text, [2, 2], ':'),
    isValid: (text) => /^([01]\d|2[0-3]):[0-5]\d$/.test(text),
  },
}

/** The fixed format of a report field, if it has one. */
export const getReportFormat = (key: string) => REPORT_FORMATS[key]

export const isWrongFormat = (key: string, value: string) =>
  value !== '' && getReportFormat(key)?.isValid(value) === false
