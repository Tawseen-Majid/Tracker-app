import type { ReactNode } from 'react'

export function Badge({ tone = 'gray', children }: { tone?: string; children: ReactNode }) {
  return <span className={`badge badge-${tone}`}>{children}</span>
}

export const priorityTone: Record<string, string> = {
  low: 'gray',
  medium: 'blue',
  high: 'orange',
  urgent: 'red',
}

export const typeTone: Record<string, string> = {
  bug: 'red',
  task: 'blue',
  story: 'purple',
}
