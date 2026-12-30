import { isAxiosError } from 'axios'

/** The reason that the server gives for refusing a request, or the fallback. */
export const getRefusal = (error: unknown, fallback: string) => {
  const detail: unknown = isAxiosError(error) ? error.response?.data?.detail : undefined
  return typeof detail === 'string' ? detail : fallback
}
