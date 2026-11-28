import { isAxiosError } from 'axios'

/** Extracts the message from the API error format {error:{code,message}}. */
export function getErrorMessage(e: unknown): string {
  if (isAxiosError(e)) {
    const msg = e.response?.data?.error?.message
    if (typeof msg === 'string') return msg
    if (!e.response) return 'Cannot reach the server'
  }
  return e instanceof Error ? e.message : 'Something went wrong'
}
