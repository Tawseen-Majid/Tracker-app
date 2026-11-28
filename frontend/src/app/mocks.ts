import { setupWorker } from 'msw/browser'
import type { RequestHandler } from 'msw'

// Collects every features/*/mocks.ts (export const handlers) when VITE_MOCK=1.
const mods = import.meta.glob('../features/*/mocks.ts', { eager: true }) as Record<
  string,
  { handlers?: RequestHandler[] }
>

export async function startMocks() {
  const handlers = Object.values(mods).flatMap((m) => m.handlers ?? [])
  await setupWorker(...handlers).start({ onUnhandledRequest: 'bypass' })
}
