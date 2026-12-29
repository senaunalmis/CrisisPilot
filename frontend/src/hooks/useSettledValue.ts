import { useEffect, useState } from 'react'

/** The value once it has stopped changing for a moment, e.g. after several quick clicks. */
export const useSettledValue = <Value>(value: Value, delayMs = 400): Value => {
  const [settled, setSettled] = useState(value)

  useEffect(() => {
    const timer = setTimeout(() => setSettled(value), delayMs)
    return () => clearTimeout(timer)
  }, [value, delayMs])

  return settled
}
