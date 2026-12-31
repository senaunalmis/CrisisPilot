import type { MouseEvent } from 'react'

/** Opens the calendar on a click anywhere in the field, not only on its small icon. */
export const openPicker = (event: MouseEvent<HTMLInputElement>) => event.currentTarget.showPicker()

/** The value of a date field for a stored moment, in the time zone of the user. */
export const toDateInput = (moment: string | null) => {
  if (!moment) return ''
  const date = new Date(moment)
  return new Date(date.getTime() - date.getTimezoneOffset() * 60_000).toISOString().slice(0, 10)
}

/** The end of the chosen day, because the whole day still counts. */
export const fromDateInput = (day: string) => (day ? new Date(`${day}T23:59:59`).toISOString() : null)
